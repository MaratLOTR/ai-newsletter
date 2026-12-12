from __future__ import annotations

import json
import re
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import Mock

import pytest

from pipeline import render


@pytest.fixture
def issue():
    sample = Path(__file__).resolve().parents[1] / "examples" / "issue.json"
    return json.loads(sample.read_text(encoding="utf-8"))


@pytest.fixture
def measured_heights(monkeypatch):
    heights = {}

    def query(command, **_kwargs):
        source = Path(command[2]).read_text(encoding="utf-8")
        keys = re.findall(r'key: "(\d+:\d+:\d+:\d+)"', source)
        rows = [{"key": key, "height": heights.get(key, 274)} for key in keys]
        return CompletedProcess(command, 0, stdout=json.dumps(rows))

    monkeypatch.setattr(render.subprocess, "run", query)
    return heights


@pytest.mark.parametrize("item_count", [0, 1], ids=["empty", "lead-only"])
def test_measured_plan_skips_typst_when_there_are_no_inner_pages(monkeypatch, issue, item_count):
    issue["items"] = issue["items"][:item_count]
    run = Mock()
    monkeypatch.setattr(render.subprocess, "run", run)

    assert render._measured_plan(issue, "typst") == []
    run.assert_not_called()


def test_measured_plan_prefers_a_fuller_layout_on_fewer_pages(issue, measured_heights):
    issue["items"] = issue["items"][:3]
    measured_heights.update({
        "0:2:2:1": 245,
        "0:2:2:2": 262,
        "0:2:3:2": 270,  # This composition belongs to the next page.
        "0:1:2:2": 270,
        "1:1:3:2": 270,
    })

    assert render._measured_plan(issue, "typst") == [
        {"items": issue["items"][1:], "copy_scale": 1.2, "height_mm": 262},
    ]


@pytest.mark.usefixtures("measured_heights")
def test_measured_plan_rejects_an_issue_without_a_fitting_layout(issue):
    issue["items"] = issue["items"][:2]

    with pytest.raises(RuntimeError, match="не помещаются в A4"):
        render._measured_plan(issue, "typst")


def test_write_newspaper_saves_typst_and_returns_no_pdf_without_compiler(tmp_path, monkeypatch, issue):
    monkeypatch.setattr(render.shutil, "which", lambda _name: None)
    run = Mock()
    monkeypatch.setattr(render.subprocess, "run", run)
    output = tmp_path / "issues"

    typst_path, pdf_path = render.write_newspaper(output, issue)

    assert typst_path == output / f"{issue['issue_id']}.typ"
    assert pdf_path is None
    source = typst_path.read_text(encoding="utf-8")
    assert source == (output / "latest.typ").read_text(encoding="utf-8")
    assert issue["items"][0]["headline_ru"] in source
    run.assert_not_called()


def test_write_newspaper_compiles_the_measured_layout(tmp_path, monkeypatch, issue):
    issue["items"] = issue["items"][:3]
    typst = "/mock/bin/typst"
    monkeypatch.setattr(render.shutil, "which", lambda _name: typst)
    plan = [{"items": [article]} for article in issue["items"][1:]]
    measure = Mock(return_value=plan)
    monkeypatch.setattr(render, "_measured_plan", measure)
    run = Mock(return_value=CompletedProcess([], 0))
    monkeypatch.setattr(render.subprocess, "run", run)
    output = tmp_path / "issues"
    typst_path = output / f"{issue['issue_id']}.typ"
    pdf_path = tmp_path / "pdf" / "the-agent-times.pdf"

    assert render.write_newspaper(output, issue) == (typst_path, pdf_path)

    measure.assert_called_once()
    assert measure.call_args.args == (issue, typst)
    assert typst_path.read_text(encoding="utf-8").count("#pagebreak()") == 2
    run.assert_called_once()
    assert run.call_args.args[0] == [typst, "compile", str(typst_path), str(pdf_path)]


def test_write_newspaper_reports_compiler_diagnostics(tmp_path, monkeypatch, issue):
    issue["items"] = issue["items"][:1]
    monkeypatch.setattr(render.shutil, "which", lambda _name: "/mock/bin/typst")
    run = Mock(return_value=CompletedProcess([], 1, stderr="test compiler diagnostic"))
    monkeypatch.setattr(render.subprocess, "run", run)

    with pytest.raises(RuntimeError, match="Typst.*test compiler diagnostic"):
        render.write_newspaper(tmp_path / "issues", issue)

    run.assert_called_once()


def test_write_issue_preserves_full_editorial_copy_and_source(tmp_path, monkeypatch, issue):
    article = issue["items"][0]
    write_newspaper = Mock()
    monkeypatch.setattr(render, "write_newspaper", write_newspaper)

    json_path, markdown_path = render.write_issue(tmp_path, issue)

    saved_json = json_path.read_text(encoding="utf-8")
    saved_markdown = markdown_path.read_text(encoding="utf-8")
    assert json.loads(saved_json) == issue
    assert article["summary_ru"] in saved_markdown
    assert f"[{article['source_name']}]({article['source_url']})" in saved_markdown
    assert (tmp_path / "latest.json").read_text(encoding="utf-8") == saved_json
    assert (tmp_path / "latest.md").read_text(encoding="utf-8") == saved_markdown
    write_newspaper.assert_called_once()
    assert write_newspaper.call_args.args == (tmp_path, issue)


def test_write_issue_rejects_missing_issue_id_before_writing_files(tmp_path, issue):
    del issue["issue_id"]
    output = tmp_path / "issues"

    with pytest.raises(ValueError, match="issue_id"):
        render.write_issue(output, issue)

    assert not output.exists()
