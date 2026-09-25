# AGENTS.md

## Current project goal

The current task is to improve the visual design and layout of the existing Typst newspaper template.

The main working file is:

```text
main.typ
```

At this stage, focus **only on the newspaper template and visual quality**.

Do not build content collection, RSS processing, ranking, summarization, automation pipelines, databases, APIs, or other publishing infrastructure unless explicitly requested.

---

# Primary objective

Turn the existing `main.typ` into a polished technical newspaper template.

The final result should feel like an actual editorial newspaper rather than:

* a web page printed to PDF;
* a dashboard;
* a collection of cards;
* a technical report;
* a newsletter made from stacked blocks.

The design should be dense, readable and visually interesting.

---

# Format

The current target format is:

```text
A4
```

Keep A4 unless explicitly requested otherwise.

Current page setup:

```typst
#set page(
  paper: "a4",
  margin: (x: 10mm, y: 10mm),
)
```

Margins may be adjusted slightly when it clearly improves composition, but do not change the page format.

The template should work well:

* on screen;
* as a PDF;
* when printed on A4.

---

# Existing design

The current `main.typ` is the starting point and visual reference.

It already contains useful concepts:

* `THE AGENT TIMES` masthead;
* issue metadata;
* horizontal rules;
* section headers;
* asymmetric first-page layout;
* multi-column text;
* article hierarchy;
* source attribution;
* several page compositions.

Improve these rather than replacing the entire design without reason.

---

# Design direction

The desired visual language is:

* editorial;
* technical;
* serious but not boring;
* compact;
* modern newspaper;
* information-dense;
* clearly structured.

Prefer traditional newspaper composition combined with restrained modern typography.

Avoid making it look like a corporate report.

---

# Visual hierarchy

A reader should immediately understand:

1. newspaper identity;
2. main story;
3. secondary stories;
4. section hierarchy;
5. article boundaries;
6. source information.

Not every article should look equally important.

Use several levels of hierarchy.

For example:

### Lead story

* largest headline;
* optional deck / subtitle;
* larger visual area;
* may span several columns.

### Major article

* medium headline;
* substantial body;
* clear visual separation.

### Secondary article

* smaller headline;
* compact text.

### Short item

* very compact;
* useful for filling narrow areas or balancing a page.

Avoid repeating exactly the same article component everywhere.

---

# First page

The first page should be visually stronger than internal pages.

Preserve the newspaper masthead:

```text
THE AGENT TIMES
```

The first page should normally include:

```text
masthead
issue metadata
main headline
lead story
secondary stories
```

The masthead should be recognizable but should not consume excessive vertical space.

Issue metadata can include:

```text
date
issue number
topics
```

Example:

```text
25 СЕНТЯБРЯ 2026
ВЫПУСК №1
AI • AGENTS • BACKEND • EVAL
```

---

# Page composition

Do not use one identical layout for every page.

Different pages may use:

```typst
#grid(columns: (3fr, 1fr))
```

```typst
#grid(columns: (1fr, 1fr))
```

or nested newspaper columns:

```typst
#columns(3)
```

Choose composition based on content hierarchy.

Variation between pages is desirable when it remains visually coherent.

---

# Columns

The newspaper should use columns actively.

Useful configurations include:

* 2-column page sections;
* 3-column article body;
* narrow sidebar;
* asymmetric lead-story layouts.

Keep gutters compact but clearly visible.

Current values around:

```text
3–5 mm
```

are a reasonable starting range.

Avoid:

* extremely narrow text columns;
* columns with only a few lines of text;
* awkward isolated fragments.

---

# Typography

Typography is one of the highest priorities.

The body should remain comfortable to read despite the dense layout.

Current baseline:

```typst
#set text(
  lang: "ru",
  size: 8.4pt,
)

#set par(
  justify: true,
  leading: 0.55em,
)
```

These values are not sacred.

Adjust them if necessary.

Evaluate:

* body size;
* leading;
* paragraph spacing;
* headline sizes;
* line lengths;
* metadata size;
* source size.

---

# Fonts

Do not use:

* Barlow;
* Syne.

Prefer typography suitable for editorial reading.

A serif body font is preferred.

It is acceptable to use a restrained sans-serif font for:

* metadata;
* section labels;
* issue information;

if this improves hierarchy.

Do not introduce many different font families.

Aim for approximately:

```text
1–2 font families
```

with weight and size variations providing most of the hierarchy.

---

# Headlines

Headline typography should receive particular attention.

Avoid headlines that:

* look like web page headings;
* wrap awkwardly;
* dominate half of the page;
* are visually disconnected from the article.

Use clearly differentiated headline levels.

Potential hierarchy:

```text
masthead
page headline
lead headline
article headline
short-item headline
```

The hierarchy should remain consistent throughout the newspaper.

---

# Body text

Body text should be:

* justified;
* compact;
* readable;
* visually calm.

Avoid extremely tight text solely to fit more content.

Pay attention to:

* rivers in justified text;
* very short final lines;
* orphaned lines;
* cramped paragraph transitions.

---

# Rules and separators

The existing design uses:

```typst
#let thin-rule = line(...)
#let thick-rule = line(...)
```

Horizontal rules are part of the visual identity.

Use them deliberately.

Good uses:

* masthead separation;
* section separation;
* article groups;
* footer elements.

Avoid surrounding every article with borders.

The newspaper should not become a grid of boxes.

---

# Section headers

Current section headers such as:

```text
RESEARCH • MULTI-AGENT
TOOLS • PYTHON • PROTOCOLS
EVAL • OBSERVABILITY • SAFETY
```

are useful.

Improve their appearance if necessary.

They should act as navigation without consuming too much space.

---

# Images

At this stage:

**Do not generate images.**

Do not add:

* AI image generation;
* image generation APIs;
* image prompts;
* automated illustration workflows.

Existing image files may be used for testing the layout.

The layout should also remain functional when images are removed.

Do not design the newspaper in a way that requires every article to have an image.

---

# Image layout

When existing images are used, treat them as editorial elements rather than decorative banners.

Avoid always using:

```text
image
headline
text
```

for every article.

Possible compositions:

* large lead image;
* image spanning multiple columns;
* image next to article;
* article without image;
* small supporting visual.

Maintain consistent crop quality.

Do not distort images.

---

# Captions

Captions should be visually subordinate.

They should normally be smaller than body text.

Keep them close to the corresponding image.

Avoid captions becoming visually confused with article text.

---

# Sources

Source attribution is mandatory for the template.

Current approach:

```typst
#let source(text) = {
  ...
}
```

Sources should be:

* visible;
* understated;
* clearly separated from article body.

Do not make source labels visually dominant.

---

# Spacing

Spacing should be systematic rather than arbitrary.

Review:

* masthead spacing;
* headline-to-body spacing;
* article-to-article spacing;
* image spacing;
* section spacing;
* rule spacing.

Avoid repeatedly adding random:

```typst
#v(...)
```

values to fix isolated problems.

Where possible, establish reusable spacing rules.

---

# Page balance

Every page should feel intentionally composed.

Watch for:

* large empty rectangles;
* one overloaded column beside an empty one;
* article endings leaving awkward gaps;
* images creating unusable spaces;
* headlines stranded at the bottom of columns.

Small whitespace is good.

Large accidental whitespace is not.

---

# Reusable components

The current file already has:

```typst
source(...)
article(...)
section(...)
```

Improve these where useful.

Additional components may be introduced when they simplify the design, for example:

```typst
masthead(...)
lead-article(...)
small-article(...)
issue-meta(...)
caption(...)
```

Do not create components merely for abstraction.

A component should solve a repeated visual pattern.

---

# Refactoring

Visual improvements may require restructuring `main.typ`.

That is allowed.

However:

* preserve working behavior;
* avoid unnecessary architectural rewrites;
* keep the template understandable;
* do not introduce external frameworks.

Splitting the template into:

```text
main.typ
styles.typ
components.typ
```

is acceptable if the file becomes difficult to maintain.

It is not required at the current stage.

---

# Content

The current article text is **test content used to stress-test the layout**.

Do not spend significant effort rewriting articles.

Do not research or fact-check the test articles unless explicitly requested.

The content exists mainly to test:

* short articles;
* long articles;
* headlines;
* multiple pages;
* different column lengths;
* sources;
* images.

Minor text changes are acceptable when useful for testing layout behavior.

---

# No automation yet

Do not implement:

* RSS ingestion;
* article scraping;
* article ranking;
* LLM summarization;
* issue JSON generation;
* scheduled generation;
* content databases;
* APIs.

Those belong to later stages of the project.

The current milestone is purely:

```text
high-quality reusable newspaper template
```

---

# Workflow for Codex

When working on the template:

1. Read the existing `main.typ`.
2. Identify the visual problem being addressed.
3. Make a focused change.
4. Compile the Typst document.
5. Inspect the generated PDF visually.
6. Look for regressions on all pages.
7. Iterate if obvious defects remain.
8. Keep unrelated parts unchanged.

Do not consider a task complete merely because Typst compiles.

---

# Visual validation

After every meaningful layout change, inspect the PDF.

Check:

* headline wrapping;
* column balance;
* body readability;
* whitespace;
* page density;
* source placement;
* image cropping;
* caption placement;
* page breaks;
* alignment;
* visual hierarchy.

Specifically look for:

```text
overflow
underflow
orphan headings
isolated lines
huge empty areas
tiny unreadable text
broken grids
awkward page endings
```

---

# Codex autonomy

Codex may independently:

* tune typography;
* adjust font sizes;
* adjust margins slightly;
* adjust gutters;
* adjust spacing;
* improve hierarchy;
* improve rules and separators;
* modify article composition;
* extract reusable Typst components;
* rebalance pages;
* fix obvious layout defects.

Codex should not independently:

* change A4 to another format;
* replace Typst;
* add content automation;
* generate images;
* redesign the entire visual identity without reason;
* introduce heavy dependencies.

---

# Design iteration

Prefer iterative improvement.

For example:

```text
typography
    ↓
masthead
    ↓
first-page hierarchy
    ↓
internal page composition
    ↓
spacing
    ↓
page balance
    ↓
final polish
```

Do not attempt a huge rewrite unless the existing structure makes incremental improvement impossible.

---

# Definition of Done

The current template milestone is complete when:

1. all pages compile correctly;
2. the A4 PDF looks intentionally designed;
3. typography is readable;
4. the first page has clear visual hierarchy;
5. internal pages are visually varied but consistent;
6. whitespace is balanced;
7. article hierarchy is obvious;
8. sources and captions are legible but unobtrusive;
9. pages do not look like web cards or a corporate report;
10. the template works with both long and short article content;
11. image absence does not fundamentally break the layout.

---

# Core principle

When deciding between two design options, prefer the one that makes the result feel more like:

> **a well-designed technical newspaper**

and less like:

> **a generated PDF containing several articles**.
