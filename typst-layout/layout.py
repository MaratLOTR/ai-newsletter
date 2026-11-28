"""Measured Typst shapes + a fixed region library + CP-SAT page composition."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import logging
from pathlib import Path
import re
import subprocess
import tempfile
from zoneinfo import ZoneInfo

from ortools.sat.python import cp_model

ROOT = Path(__file__).resolve().parent
GAP = 4.0
WIDTH = 190.0
BOTTOM = 267.0  # A4 content height 277 mm, with 10 mm reserved for the footer.
SCALE = 10  # CP-SAT works in integer tenths of a millimetre.


class LayoutInfeasible(RuntimeError):
    """The measured articles cannot fit the configured page limit."""


def units(mm):
    return math.ceil(mm * SCALE - 1e-7)


def from_pipeline(issue):
    if not isinstance(issue, dict) or not isinstance(issue.get('items'), list) or not issue['items']:
        raise ValueError('Collector issue must contain a nonempty items array')
    if not isinstance(issue.get('issue_id'), str) or not issue['issue_id'].strip():
        raise ValueError('Collector issue needs issue_id')
    if not isinstance(issue.get('generated_at'), str):
        raise ValueError('Collector issue needs generated_at')
    timestamp = dt.datetime.fromisoformat(issue['generated_at'].replace('Z', '+00:00'))
    if timestamp.tzinfo is None:
        raise ValueError('generated_at must include a timezone')
    sections = dict(news='ТЕХНОЛОГИИ', engineering='ИНЖЕНЕРИЯ', research='ИССЛЕДОВАНИЯ',
                    salavat='САЛАВАТ ЮЛАЕВ', tottenham='ТОТТЕНХЭМ', interesting='ЛЮБОПЫТНОЕ', humor='ЮМОР')
    articles, urls = [], set()
    for index, item in enumerate(issue['items']):
        if not isinstance(item, dict):
            raise ValueError('Collector items must be objects')
        for key in ('id', 'headline_ru', 'summary_ru', 'source_name', 'source_url'):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f'Collector article requires {key}')
        if item['source_url'] in urls:
            raise ValueError('Duplicate collector source URL')
        urls.add(item['source_url'])
        section = item.get('section_label') or sections.get(item.get('section'), 'МАТЕРИАЛЫ')
        short_label = item.get('section_short_label') or section
        if item.get('satire'):
            section = short_label + ' / САТИРА'
        article = dict(id=item['id'], title=item['headline_ru'], body=item['summary_ru'],
                       section=section, section_short_label=short_label,
                       source=item['source_name'], url=item['source_url'],
                       priority=max(1, 10 - index), required=True)
        if item.get('section_genre'):
            article['section_genre'] = item['section_genre']
        if item.get('deck_ru'):
            article['deck'] = item['deck_ru']
        if isinstance(item.get('image'), dict) and item['image'].get('path'):
            image = item['image']
            article['image'] = image['path']
            caption = image.get('caption', '').strip()
            credit = image.get('credit', '').strip()
            article['caption'] = '. '.join(part for part in (caption, credit) if part) or f"Фото: {item['source_name']}"
        articles.append(article)
    return dict(date=timestamp.astimezone(ZoneInfo('Asia/Yekaterinburg')).strftime('%d.%m.%Y'),
                number=issue['issue_id'], articles=articles)


def load_issue(path, *, pipeline_format=False):
    issue = json.loads(path.read_text())
    if pipeline_format:
        issue = from_pipeline(issue)
    if not isinstance(issue, dict):
        raise ValueError('Issue must be a JSON object')
    for field in ('date', 'number'):
        if not isinstance(issue.get(field), str) or not issue[field].strip():
            raise ValueError(f'{field} must be a nonempty string')
    articles = issue.get('articles')
    if not isinstance(articles, list) or not articles:
        raise ValueError('articles must be a nonempty array')
    seen = set()
    for a in articles:
        if not isinstance(a, dict):
            raise ValueError('Each article must be a JSON object')
        for field in ('id', 'title', 'body', 'section', 'source'):
            if not isinstance(a.get(field), str) or not a[field].strip():
                raise ValueError(f'Article requires nonempty {field}')
        if a['id'] in seen:
            raise ValueError('Article IDs must be unique')
        seen.add(a['id'])
        priority = a.get('priority', 1)
        if type(priority) is not int or not 1 <= priority <= 10:
            raise ValueError('priority must be an integer from 1 to 10')
        if type(a.get('required', True)) is not bool:
            raise ValueError('required must be boolean')
        for field in ('deck', 'caption', 'url', 'short_body', 'section_short_label', 'section_genre'):
            if field in a and (not isinstance(a[field], str) or not a[field].strip()):
                raise ValueError(f'{field} must be a nonempty string when supplied')
        if a.get('url') and not a['url'].startswith(('https://', 'http://')):
            raise ValueError('Source URL must use http(s)')
        if 'image' in a:
            if not isinstance(a['image'], str) or not a['image'].strip():
                raise ValueError('image must be a nonempty path string')
            image = (path.parent / a['image']).resolve()
            if pipeline_format and (Path(a['image']).is_absolute() or not image.is_relative_to(path.parent.resolve())):
                logging.warning('Skipping nonportable collector image: %s', a['id'])
                a.pop('image')
                a.pop('caption', None)
                continue
            if not image.is_file():
                if pipeline_format:
                    logging.warning('Skipping missing collector image: %s', a['id'])
                    a.pop('image')
                    a.pop('caption', None)
                    continue
                raise ValueError(f'Image not found: {image}')
            a['image'] = str(image)
    labels = dict.fromkeys(article.get('section_short_label', article['section']) for article in articles)
    issue['topic_line'] = ' · '.join(labels)[:60]
    return issue


def split_copy(text, count):
    """Contiguous sentence groups; never generate, truncate, or duplicate copy."""
    sentences = re.split(r'(?<=[.!?…])\s+', text.strip())
    groups = []
    start = 0
    for index in range(count - 1):
        remaining = sum(len(s) for s in sentences[start:])
        target = remaining / (count - index)
        end = start
        size = 0
        while end < len(sentences) - (count - index - 1):
            next_size = size + len(sentences[end])
            if end > start and abs(size - target) < abs(next_size - target):
                break
            size = next_size
            end += 1
        if end == start:
            break
        groups.append(' '.join(sentences[start:end]))
        start = end
    groups.append(' '.join(sentences[start:]))
    return groups


def make_shapes(issue):
    shapes = []
    features = [i for i, a in enumerate(issue['articles']) if len(a['body']) >= 1000]
    lead = max(features or range(len(issue['articles'])), key=lambda i: issue['articles'][i].get('priority', 1))
    for i, a in enumerate(issue['articles']):
        # Thirds share the existing four-column coordinate system.
        for span in (1, 4 / 3, 2, 8 / 3, 3, 4):
            width = (WIDTH - 3 * GAP) / 4 * span + GAP * (span - 1)
            headlines = (12, 13) if span < 2 else ((24, 26) if i == lead and span >= 8 / 3 else (15.5, 18))
            versions = [('full', a['body'])]
            if a.get('short_body'):
                versions.append(('short', a['short_body']))
            modes = ('top', 'side') if a.get('image') and span >= 2 else (('top',) if a.get('image') else ('none',))
            if len(a['body']) < 350 or a.get('caption', '').strip().casefold().endswith(' logo'):
                modes = ('none',)
            for version, body in versions:
                # Briefs need a narrow region, rather than a few lines in wide columns.
                if len(body) < 1000 and span > 2:
                    continue
                for headline in headlines:
                    for mode in modes:
                        if mode == 'side':
                            columns = 2 if span >= 8 / 3 else 1
                        else:
                            columns = 1 if len(body) < 1000 else max(1, round(span - 1))
                        shapes.append(dict(article=i, span=span, width=width, lead=i == lead,
                                           headline=headline, version=version,
                                           image_mode=mode, image_height=28 if span >= 3 else (30 if span == 1 else 42),
                                           groups=split_copy(body, columns)))
    return shapes, lead


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def typst(command, build, selector=None):
    args = (['typst', 'eval', f'query({selector}).map(it => it.value)', '--in', str(ROOT / 'main.typ')]
            if command == 'query' else ['typst', command, str(ROOT / 'main.typ')])
    args += ['--root', '/']
    for name in ('issue', 'shapes', 'plan'):
        path = build / f'{name}.json'
        if path.exists() and (name != 'plan' or selector == '<placed>' or command == 'compile'):
            args += ['--input', f'{name}={path}']
    if command != 'query':
        args += [str(build / 'newspaper.pdf')]
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    if 'warning:' in result.stderr:
        raise RuntimeError(f'Typst warnings require attention:\n{result.stderr}')
    return json.loads(result.stdout) if command == 'query' else None


def measure(issue, shapes, build):
    dump(build / 'issue.json', issue)
    dump(build / 'shapes.json', shapes)
    measured = typst('query', build, '<shape>')
    if len(measured) != len(shapes):
        raise RuntimeError('Incomplete shape measurements')
    for row in measured:
        shape = shapes[row['id']]
        shape['height'] = row['height']
        if abs(row['width'] - shape['width']) > .02 or row['height'] <= 0:
            raise RuntimeError('Unexpected Typst measurement')
    headers = typst('query', build, '<header>')
    # A short photo beside a long column leaves a large empty rectangle.
    shapes[:] = [shape for shape, row in zip(shapes, measured) if row.get('side_gap', 0) <= 30]
    dump(build / 'shapes.json', shapes)
    return {row['first']: row['height'] for row in headers}


def templates(top):
    """Regions are article-independent; articles can stack freely inside each."""
    h = BOTTOM - top
    col = (WIDTH - 3 * GAP) / 4
    library = {
        'full-width': [(0, top, 4, h)],
        'lead-sidebar': [(0, top, 3, h), (3 * (col + GAP), top, 1, h)],
        'paired': [(0, top, 2, h), (2 * (col + GAP), top, 2, h)],
        'columns': [(j * (col + GAP), top, 1, h) for j in range(4)],
        'thirds': [(j * (WIDTH + GAP) / 3, top, 4 / 3, h) for j in range(3)],
        'lead-thirds': [(0, top, 8 / 3, h), (2 * (WIDTH + GAP) / 3, top, 4 / 3, h)],
    }
    for percent in (36, 48, 60):
        upper = h * percent / 100
        library[f'feature-{percent}'] = [
            (0, top, 4, upper),
            (0, top + upper + GAP, 2, h - upper - GAP),
            (2 * (col + GAP), top + upper + GAP, 2, h - upper - GAP),
        ]
    return library


def solve(issue, shapes, headers, lead, max_pages, seconds):
    model = cp_model.CpModel()
    lead_span = 2 if len(issue['articles'][lead].get('body', '')) < 1000 else 8 / 3
    used = [model.new_bool_var(f'page_{p}') for p in range(max_pages)]
    choices = [[] for _ in issue['articles']]
    entries, page_templates, quality, missing, page_slacks = [], [], [], [], []
    for p in range(max_pages):
        if p:
            model.add(used[p] <= used[p - 1])
        regions_by_template = templates(math.ceil(headers[p == 0] + 5))
        page_templates.append({})
        xs, ys, on_page, area_slacks = [], [], [], []
        for name, regions in regions_by_template.items():
            active = model.new_bool_var(f'{p}_{name}')
            page_templates[p][name] = active
            if p == 0 and lead_span > 2 and name not in ('lead-thirds', 'lead-sidebar'):
                quality.append(300000 * active)
            for r, (x, y, span, height) in enumerate(regions):
                options = []
                region_h = math.floor((y + height) * SCALE + 1e-7) - units(y)
                for s, shape in enumerate(shapes):
                    a = shape['article']
                    if shape['span'] != span or units(shape['height']) + units(GAP) > region_h:
                        continue
                    if a == lead and (p != 0 or span < lead_span):
                        continue
                    selected = model.new_bool_var(f'{p}_{name}_{r}_{s}')
                    start = model.new_int_var(units(y), units(y) + region_h - units(shape['height']) - units(GAP), f'y_{p}_{name}_{r}_{s}')
                    model.add(selected <= active)
                    if a == lead:
                        model.add(start == units(y)).only_enforce_if(selected)
                        if r != 0:
                            model.add(selected == 0)
                    padded_h = units(shape['height']) + units(GAP)
                    xs.append(model.new_optional_fixed_size_interval_var(units(x), units(shape['width']), selected, f'x_{p}_{name}_{r}_{s}'))
                    ys.append(model.new_optional_fixed_size_interval_var(start, padded_h, selected, f'h_{p}_{name}_{r}_{s}'))
                    choices[a].append(selected)
                    on_page.append(selected)
                    options.append((selected, padded_h))
                    entries.append((selected, start, p, name, r, s, x))
                    priority = issue['articles'][a].get('priority', 1)
                    penalty = p * priority * 400 + units(y) * priority
                    penalty += 100000 if shape['version'] == 'short' else 0
                    penalty += max(0, shape['headline'] - (23 if a == lead else 14)) * 100
                    # Long headlines need editorial column widths, not narrow towers.
                    if span == 1:
                        penalty += max(0, len(issue['articles'][a].get('title', '')) - 45) * 500
                    quality.append(penalty * selected)
                    # An absent option contributes no artificial coordinate cost.
                    position_cost = model.new_int_var(0, units(BOTTOM), f'pos_{p}_{name}_{r}_{s}')
                    model.add(position_cost == start - units(y)).only_enforce_if(selected)
                    model.add(position_cost == 0).only_enforce_if(~selected)
                    quality.append(position_cost)
                slack = model.new_int_var(0, region_h, f'slack_{p}_{name}_{r}')
                model.add(slack == region_h * active - sum(v * h for v, h in options))
                width = (WIDTH - 3 * GAP) / 4 * span + GAP * (span - 1)
                area = model.new_int_var(0, units(BOTTOM) * 190, f'area_{p}_{name}_{r}')
                model.add(area == slack * round(width))
                area_slacks.append(area)
                quality.append(area)
        model.add(sum(page_templates[p].values()) == used[p])
        model.add(sum(on_page) >= used[p])
        model.add_no_overlap_2d(xs, ys)
        worst = model.new_int_var(0, units(BOTTOM) * 190, f'worst_{p}')
        model.add_max_equality(worst, area_slacks)
        quality.append(2 * worst)
        page_slack = model.new_int_var(0, units(BOTTOM) * 190, f'page_slack_{p}')
        model.add(page_slack == sum(area_slacks))
        page_slacks.append(page_slack)
    # Balance whole pages too, rather than leaving a lone brief on the last one.
    worst_page = model.new_int_var(0, units(BOTTOM) * 190, 'worst_page')
    model.add_max_equality(worst_page, page_slacks)
    quality.append(10 * worst_page)
    for i, a in enumerate(issue['articles']):
        if a.get('required', True) or i == lead:
            model.add(sum(choices[i]) == 1)
        else:
            included = model.new_bool_var(f'included_{i}')
            model.add(sum(choices[i]) == included)
            missing.append((1 - included) * a.get('priority', 1))
    # First minimize omitted editorial value and page count, then composition.
    primary = sum(used) + (max_pages + 1) * sum(missing)
    model.minimize(primary)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_search_workers = 4
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        error = LayoutInfeasible if status == cp_model.INFEASIBLE else RuntimeError
        raise error(f'No layout: {solver.status_name(status)}. Increase --max-pages or supply an editorial short_body; text is never clipped.')
    primary_status = solver.status_name(status)
    primary_value = round(solver.objective_value)
    selected_entries = [(e, solver.value(e[1])) for e in entries if solver.boolean_value(e[0])]
    selected_templates = [{name: solver.boolean_value(v) for name, v in opts.items()} for opts in page_templates]
    model.add(primary == primary_value)
    model.minimize(sum(quality))
    status = solver.solve(model)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        selected_entries = [(e, solver.value(e[1])) for e in entries if solver.boolean_value(e[0])]
        selected_templates = [{name: solver.boolean_value(v) for name, v in opts.items()} for opts in page_templates]
    pages = []
    for p, opts in enumerate(selected_templates):
        active = [name for name, value in opts.items() if value]
        if not active:
            continue
        articles = []
        for (_, _, page, name, region, s, x), y in selected_entries:
            if page == p:
                shape = shapes[s]
                articles.append(dict(shape=s, region=region, x=x, y=y / SCALE,
                                     width=shape['width'], height=units(shape['height']) / SCALE))
        pages.append(dict(template=active[0], articles=sorted(articles, key=lambda a: (a['y'], a['x']))))
    placed = {shapes[a['shape']]['article'] for p in pages for a in p['articles']}
    return dict(pages=pages, primary_status=primary_status,
                composition_status=solver.status_name(status),
                omitted=[a['id'] for i, a in enumerate(issue['articles']) if i not in placed])


def validate_plan(issue, shapes, headers, plan):
    seen = set()
    for p, page in enumerate(plan['pages']):
        regions = templates(math.ceil(headers[p == 0] + 5))[page['template']]
        for entry in page['articles']:
            shape = shapes[entry['shape']]
            a = shape['article']
            if a in seen:
                raise ValueError('Duplicate article placement')
            seen.add(a)
            x, y, span, h = regions[entry['region']]
            if (abs(entry['x'] - x) > .02 or shape['span'] != span
                    or entry['y'] < y - .02
                    or entry['y'] + entry['height'] + GAP > y + h + .15
                    or entry['x'] + entry['width'] > WIDTH + .02
                    or entry['y'] + entry['height'] > BOTTOM + .02):
                raise ValueError('Article outside its region')
        for i, a in enumerate(page['articles']):
            for b in page['articles'][i + 1:]:
                if (a['x'] < b['x'] + b['width'] - .02 and b['x'] < a['x'] + a['width'] - .02
                        and a['y'] < b['y'] + b['height'] + GAP - .02
                        and b['y'] < a['y'] + a['height'] + GAP - .02):
                    raise ValueError('Overlapping articles')
    if any(i not in seen for i, a in enumerate(issue['articles']) if a.get('required', True)):
        raise ValueError('Missing mandatory article')


def verify_render(plan, shapes, actual):
    expected = [(p + 1, e, shapes[e['shape']]) for p, page in enumerate(plan['pages']) for e in page['articles']]
    if len(actual) != len(expected):
        raise ValueError('Rendered article count differs from plan')
    by_id = {row['id']: row for row in actual}
    if len(by_id) != len(actual) or set(by_id) != {s['article'] for _, _, s in expected}:
        raise ValueError('Rendered article identities differ from plan')
    for p, e, shape in expected:
        row = by_id[shape['article']]
        if (row['page'] != p or abs(row['x'] - e['x'] - 10) > .05
                or abs(row['y'] - e['y'] - 10) > .05
                or abs(row['height'] - shape['height']) > .02
                or abs(row['width'] - e['width']) > .02):
            raise ValueError(f'Rendered geometry differs for article {shape["article"]}: {row}')


def preflight_images(issue):
    skipped = []
    with tempfile.TemporaryDirectory(prefix='newspaper-images-') as folder:
        probe = Path(folder) / 'image.typ'
        for article in issue['articles']:
            if not article.get('image'):
                continue
            probe.write_text('#set page(width: 10mm, height: 10mm, margin: 0pt)\n'
                             f'#image({json.dumps(article["image"])}, width: 10mm, height: 10mm)')
            try:
                result = subprocess.run(['typst', 'compile', str(probe), str(Path(folder) / 'image.pdf'), '--root', '/'],
                                        capture_output=True, text=True, timeout=15)
                if result.returncode == 0 and 'warning:' not in result.stderr:
                    continue
            except subprocess.TimeoutExpired:
                pass
            logging.warning('Skipping undecodable collector image: %s', article['id'])
            skipped.append(article['id'])
            article.pop('image')
            article.pop('caption', None)
    return skipped


def compose(issue, build, max_pages, seconds):
    images = [a['id'] for a in issue['articles'] if a.get('image')]
    shapes, lead = make_shapes(issue)
    headers = measure(issue, shapes, build)
    fallback = False
    try:
        plan = solve(issue, shapes, headers, lead, max_pages, seconds)
    except LayoutInfeasible:
        if not images:
            raise
        logging.warning('Images do not fit page limit; retrying with complete text and no images')
        fallback = True
        for article in issue['articles']:
            article.pop('image', None)
            article.pop('caption', None)
        shapes, lead = make_shapes(issue)
        headers = measure(issue, shapes, build)
        plan = solve(issue, shapes, headers, lead, max_pages, seconds)
    plan['image_fallback'] = fallback
    plan['images_removed_for_fit'] = images if fallback else []
    return plan, shapes, headers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('issue', type=Path)
    parser.add_argument('--pipeline-issue', action='store_true', help='Read the existing collector issue format')
    parser.add_argument('--output', type=Path, default=ROOT / 'build')
    parser.add_argument('--max-pages', type=int, default=4)
    parser.add_argument('--seconds', type=float, default=10, help='Time limit per optimization pass')
    args = parser.parse_args()
    if args.max_pages < 1 or not math.isfinite(args.seconds) or args.seconds <= 0:
        parser.error('max-pages and seconds must be positive')
    build = args.output.resolve()
    build.mkdir(parents=True, exist_ok=True)
    (build / 'verification.json').unlink(missing_ok=True)
    issue = load_issue(args.issue.resolve(), pipeline_format=args.pipeline_issue)
    skipped = preflight_images(issue) if args.pipeline_issue else []
    plan, shapes, headers = compose(issue, build, args.max_pages, args.seconds)
    plan['images_skipped_decode'] = skipped
    validate_plan(issue, shapes, headers, plan)
    dump(build / 'plan.json', plan)
    typst('compile', build)
    actual = typst('query', build, '<placed>')
    verify_render(plan, shapes, actual)
    dump(build / 'verification.json', dict(valid=True, articles=actual))
    print(f'{build / "newspaper.pdf"}: {len(plan["pages"])} pages, {len(actual)} articles; '
          f'primary={plan["primary_status"]}, composition={plan["composition_status"]}; geometry verified')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError) as error:
        raise SystemExit(str(error)) from error
