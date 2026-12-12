# The Agent Times — A4 newspaper generator for Typst

[**Python test coverage · 94.5% lines · 86.3% branches**](#test-coverage)

The Agent Times turns your articles into a **print-ready A4 newspaper PDF** with a masthead, a lead story, multiple columns, and source links. Render an issue from your own text with Python and Typst, or use the optional RSS and Atom pipeline to build a newspaper from feeds. The bundled demo and automated summaries are in Russian.

[Quick start](#quick-start) · [Customize your newspaper](#customize-your-newspaper) · [RSS and Atom automation](#rss-and-atom-automation) · [Layout experiments](#layout-experiments)

## Quick start

You'll need Python 3.10+ and the [Typst CLI](https://typst.app/open-source/) on your `PATH`. Install **PT Serif** and **PT Sans** to match the preview, and run `typst fonts` to check that Typst can find them. The demo builds offline with the Python standard library and requires no API key.

From the repository root, render the [sample issue](examples/issue.json).

```sh
python3 -m pipeline.main render --issue examples/issue.json --output output/demo/issues
```

Open `output/demo/pdf/the-agent-times.pdf`. The command also writes the generated Typst source to `output/demo/issues/latest.typ` and prints both paths.

![A4 Typst newspaper preview with a masthead, lead story, sidebar, and short articles](examples/issue-preview.png)

## Customize your newspaper

### Masthead, colors, and typography

Edit [config/publication.json](config/publication.json) to set the publication name and branding.

```json
{
  "name": "The Neighborhood Gazette",
  "subtitle": "A NEWSPAPER FOR OUR NEIGHBORS",
  "accent_color": "#165E54"
}
```

| Field | Where it appears |
| --- | --- |
| `name` | Masthead, running headers, PDF metadata, and the Markdown issue title |
| `subtitle` | Above the masthead. Use `""` to hide it |
| `accent_color` | Section labels and editorial markers, in `#RRGGBB` format |

Render the same issue again to preview your changes. The [A4 Typst newspaper template](pipeline/newspaper.typ) sets the typography and hyphenation language, which defaults to Russian. Set `lang: "en"` in the template for English copy.

### Articles and source links

Copy [examples/issue.json](examples/issue.json) to `examples/my-issue.json`. Set `issue_id` and the front-page date in `period_end` using `YYYY-MM-DD`. Edit the `items` array and put the lead story first. Start with this example article.

```json
{
  "id": "library-hours",
  "rank": 1,
  "section": "city",
  "section_label": "CITY / LIBRARY",
  "section_short_label": "CITY",
  "headline_ru": "The local library opens its reading room",
  "deck_ru": "The new space will host meetings and book clubs.",
  "summary_ru": "The reading room is open Tuesday through Sunday. The library hosts a book club on Saturdays.",
  "source_name": "The editorial team",
  "source_url": "",
  "score": { "total": 80 }
}
```

`deck_ru` provides a subheadline for layouts that display one. `section_label` appears above the headline, and `section_short_label` appears in the masthead. Fill in `source_url` to make the source name a clickable link in the PDF.

```sh
python3 -m pipeline.main render --issue examples/my-issue.json --output output/demo/my-issue/issues
```

The PDF appears at `output/demo/my-issue/pdf/the-agent-times.pdf`. Use a separate output directory for each issue you want to keep. The PDF filename is fixed.

## RSS and Atom automation

The optional pipeline collects articles from feeds, stores candidates in SQLite, and selects stories by topic, recency, and editorial score. DeepSeek prepares Russian-language headlines and summaries, which the Typst renderer turns into a newspaper.

### Set up and build a test issue

If you don't already have a `.env` file, copy [.env.example](.env.example) to `.env`. Set `DEEPSEEK_API_KEY` there. The CLI loads the file from the repository root. Git ignores it. The [optional Python dependencies](requirements.txt) improve feed parsing, article extraction, and validation.

The editorial step sends each candidate's headline, text, and metadata to the DeepSeek API. Set `DEEPSEEK_MODEL` or `DEEPSEEK_BASE_URL` to override the defaults. The OpenAlex and Hugging Face integrations use `OPENALEX_API_KEY` and `HF_TOKEN`, respectively.

Review the bundled sources before running your first issue. The following command limits both collection and the size of the issue.

```sh
python3 -m pipeline.main check-config && \
python3 -m pipeline.main run-once --days 7 --max-fetched 20 --max-items 3
```

| Option | What it controls |
| --- | --- |
| `--days 7` | Article publication window. The default is seven days |
| `--max-fetched 20` | Total number of unique articles saved across all feeds. The default is 30 |
| `--max-items 3` | Target number of articles per issue. Accepts 1–15 |
| `--min-score 65` | Minimum final score out of 100. The default is 65 |
| `--section-targets city=3,culture=2` | Per-section caps for this run. Use `--section-targets none` to remove them |

`run-once` tries the next candidate when a story fails selection or editorial processing. It can make more model calls than `--max-items`. If too few stories qualify, the issue contains the stories that passed.

### Configure feeds and sections

[config/sources.json](config/sources.json) lists the available sources. The pipeline supports RSS, Atom, Habr, public Telegram channels, arXiv, Hugging Face Daily Papers, and OpenAlex. Give each source a unique `id`. Set `"enabled": false` to disable a source.

To use your own feeds, save a source list as `config/my-sources.json`. Replace the placeholder URLs with real feed URLs.

```json
{
  "sources": [
    {
      "id": "city-news",
      "name": "City News",
      "type": "rss",
      "url": "https://example.org/city.xml",
      "section": "city"
    },
    {
      "id": "events",
      "name": "Local Events",
      "type": "atom",
      "url": "https://example.org/events.xml"
    }
  ]
}
```

Save your selection rules as `config/my-topics.json`. In this example, the `city-news` feed goes directly into the `city` section. The pipeline classifies stories from `events` by matching keywords in headlines, text, or tags.

```json
{
  "topics": {
    "culture": ["exhibition", "lecture", "festival"]
  },
  "exclude": ["advertisement", "giveaway"],
  "sections": {
    "city": { "label": "CITY", "short_label": "LOCAL", "genre": "news" },
    "culture": { "label": "CULTURE", "genre": "news" }
  },
  "section_targets": {
    "city": 3,
    "culture": 2
  }
}
```

- `topics` maps keywords and phrases to sections. The first matching topic with a corresponding entry in `sections` wins.
- `exclude` applies during keyword-based selection. For a feed assigned directly to a section, set exclusions in `sections.<section>.exclude`.
- `sections` sets display labels and a genre. The available genres are `news`, `sports`, `humor`, and `general`. The built-in `tech` section can be used in section caps and source assignments.
- `section_targets` limits the number of articles per section and restricts publication to the listed sections. Use an empty object to remove section limits.

Validate the configuration and run the pipeline with both files.

```sh
python3 -m pipeline.main check-config \
  --sources config/my-sources.json --topics config/my-topics.json && \
python3 -m pipeline.main run-once \
  --sources config/my-sources.json --topics config/my-topics.json \
  --max-fetched 30 --max-items 5
```

## Output files

With the default settings, a successful `run-once` writes these files.

| Path | Contents |
| --- | --- |
| `output/pdf/the-agent-times.pdf` | A4 newspaper PDF |
| `output/issues/latest.json` | Issue data, full editorial text, and selection statistics |
| `output/issues/latest.md` | Readable Markdown issue |
| `output/issues/latest.typ` | Generated Typst source |
| `data/newsletter.sqlite3` | Collected articles, scores, and issue history |

The pipeline also saves copies named after the issue ID in `output/issues/`. To rebuild a PDF offline after changing the template, render its saved JSON.

```sh
python3 -m pipeline.main render --issue output/issues/latest.json
```

The main renderer measures typeset articles in Typst and chooses page layouts based on their height. It may shorten long summaries to fit the PDF. The full prepared text remains in JSON and Markdown. See [sample JSON and Markdown output](examples/sample-issue-output.md).

## Troubleshooting

`check-config` validates the JSON locally and reports unknown fields, duplicate source IDs or URLs, and references to unknown sections. To fetch feeds and inspect the collection report without a DeepSeek key, run the following command.

```sh
python3 -m pipeline.main collect --max-fetched 20
```

To build from that collection, run `python3 -m pipeline.main build --max-items 3`. If you passed `--sources` to `collect`, pass the same file to `build`.

| Report field | What it tells you |
| --- | --- |
| `source_counts` in the collection report | `received` counts entries returned by the queried feed. `saved` counts entries kept after deduplication and the global cap |
| `run_stats.source_counts` in the issue JSON | `in_period` counts entries in the publication window, `matched` counts candidates after initial filtering, and `selected` counts articles included in the issue |
| `run_stats.section_shortages` | The number of missing articles relative to each section's cap |

- **A section is empty.** Compare `received`, `in_period`, `matched`, and `selected`. Check keywords and exclusions if `matched` is zero. If candidates matched, check `--min-score` and the section caps. When no stories qualify, the `build` log includes per-source counts.
- **Feed collection reports errors.** The `errors` field identifies the source and the reason. Check that the feed URL serves RSS or Atom. For Telegram, use the public channel URL in the form `https://t.me/s/<channel>`.
- **The CLI prints `"pdf": null`.** Check that `typst --version` works in the same terminal, then rerun `render`. The Typst source has already been saved.
- **The PDF differs from the preview.** Run `typst fonts` and check for PT Serif and PT Sans. Font differences affect line wrapping and column height.

## Layout experiments

| Component | Purpose |
| --- | --- |
| [Main Typst template](pipeline/newspaper.typ) | A4 newspaper styles used by the Python renderer |
| [Typst + OR-Tools CP-SAT](typst-layout/README.md) | Prototype that measures articles, optimizes layout selection, and checks page geometry |
| [Postext](postext-prototype/README.md) | Separate renderer with newspaper page examples and automatic layout |

See the [pipeline reference in Russian](README_PIPELINE.md) for feed formats, editorial selection, section settings, and server deployment.

## Test coverage

This snapshot covers the Python package `pipeline/` with the tests in `tests/`.

| Scope | Lines | Branches |
| --- | ---: | ---: |
| Python pipeline | 94.5% (1772/1875) | 86.3% (651/754) |
| Newspaper renderer (`pipeline/render.py`) | 96.3% (343/356) | 91.3% (115/126) |

Run the same measurement from the repository root with pytest and coverage.py, listed in [the development requirements](requirements-dev.txt).

```sh
python3 -m coverage run --branch --source=pipeline -m pytest tests
python3 -m coverage report -m
```

The recorded run used Python 3.14 and Typst, with 129 tests passed and one `feedparser` integration test skipped because the optional package was absent.

## License

The code is available under the [PolyForm Noncommercial License 1.0.0](LICENSE). It permits use and modification for noncommercial purposes. When redistributing the code, include the license text or its URL and any required notices.
