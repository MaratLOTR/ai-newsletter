// Measurement and final rendering deliberately use the same article function.
#let issue = json(sys.inputs.at("issue"))
#let shapes = json(sys.inputs.at("shapes"))
#let plan = if "plan" in sys.inputs { json(sys.inputs.at("plan")) } else { none }
#let topic-line = issue.at("topic_line", default: "")
#let ink = rgb("#191919")
#let muted = rgb("#555555")
#let accent = rgb("#963f32")
#set page(paper: "a4", margin: 10mm)
#set text(font: "Georgia", lang: "ru", size: 9.5pt, fill: ink)
#set par(justify: true, leading: 0.4em, spacing: 0.4em)
#let meta(body, size: 6.6pt) = text(font: "Arial", size: size, fill: muted, body)
#let rule(weight: 0.4pt) = line(length: 100%, stroke: weight + muted)

#let copy(groups) = grid(
  columns: (1fr,) * groups.len(), gutter: 4mm,
  ..groups.map(group => [#text(group)]),
)
#let photo(article, shape) = [
  #context {
    let width = if shape.image_mode == "side" {
      (shape.width - 4) / if shape.span >= 8 / 3 { 3 } else { 2 }
    } else { shape.width }
    let natural = measure(image(article.image, width: width * 1mm))
    let height = calc.min(natural.height, shape.image_height * 1mm)
    image(article.image, width: natural.width * (height / natural.height), height: height)
  }
  #if article.at("caption", default: "") != "" {
    block(above: 1mm, below: 0pt)[#meta(text(article.caption), size: 6pt)]
  }
]
#let article(shape) = {
  let a = issue.articles.at(shape.article)
  let lead = shape.at("lead", default: false)
  block(width: shape.width * 1mm, breakable: false, above: 0pt, below: 0pt)[
    #set par(first-line-indent: 0pt)
    #if lead {
      line(length: 14mm, stroke: 2pt + accent)
      v(1.6mm)
    }
    #text(font: "Arial", size: 7.2pt, weight: "bold", fill: accent,
      (if lead { "В ФОКУСЕ / " } else { "" }) + upper(a.section))
    #block(above: 2mm, below: 2.3mm)[
      #set par(justify: false, leading: 0.3em)
      #text(size: shape.headline * 1pt, weight: "bold",
        style: if a.at("section_genre", default: if a.section.contains("ЮМОР") { "humor" } else { "general" }) == "humor" {
          "italic"
        } else { "normal" },
        hyphenate: false, a.title)
    ]
    #if a.at("deck", default: "") != "" {
      block(above: 0pt, below: 2mm)[
        #set par(justify: false, leading: 0.35em)
        #text(size: if shape.span == 1 { 9.2pt } else { 10.2pt }, a.deck)
      ]
    }
    #if shape.image_mode == "top" {
      photo(a, shape)
      v(2mm)
      copy(shape.groups)
    } else if shape.image_mode == "side" {
      grid(columns: if shape.span >= 8 / 3 { (1fr, 2fr) } else { (1fr, 1fr) },
        gutter: 4mm, photo(a, shape), copy(shape.groups))
    } else { copy(shape.groups) }
    #block(above: 1.5mm, below: 0pt)[
      #set par(justify: false)
      #meta([Источник: #if a.at("url", default: "") != "" {
        link(a.url, text(a.source))
      } else { text(a.source) }])
    ]
  ]
}

#let header(first) = block(width: 190mm, above: 0pt, below: 0pt)[
  #if first {
    rule(weight: 1.4pt)
    block(width: 100%, above: 2mm, below: 1mm)[
      #align(center, text(font: "Arial", size: 6.5pt, tracking: 0.16em, fill: accent,
        "ПЕРСОНАЛЬНАЯ ГАЗЕТА"))
    ]
    block(width: 100%, above: 3mm, below: 3mm)[
      #align(center, text(size: 40pt, weight: "bold", "THE AGENT TIMES"))
    ]
    rule()
    block(width: 100%, above: 2mm, below: 2mm)[
      #grid(columns: (auto, 1fr, auto),
        meta(text(issue.date), size: 7pt),
        align(center, meta(text(topic-line), size: 7pt)),
        meta([ВЫПУСК № #text(issue.number)], size: 7pt))
    ]
    rule(weight: 1.1pt)
  } else {
    grid(columns: (1fr, auto),
      meta([#strong[THE AGENT TIMES]#if topic-line != "" { text(" / " + topic-line) }], size: 7pt),
      meta(text(issue.date), size: 7pt))
    v(2mm)
    rule()
  }
]

#if plan == none {
  context {
    for (i, shape) in shapes.enumerate() {
      let size = measure(article(shape))
      let side-gap = if shape.image_mode == "side" {
        let photo-width = (shape.width * 1mm - 4mm) / if shape.span >= 8 / 3 { 3 } else { 2 }
        let body-width = shape.width * 1mm - 4mm - photo-width
        let body-height = measure(block(width: body-width)[#copy(shape.groups)]).height
        let photo-height = measure(block(width: photo-width)[#photo(issue.articles.at(shape.article), shape)]).height
        calc.abs(body-height - photo-height) / 1mm
      } else { 0 }
      [#metadata((id: i, width: size.width / 1mm, height: size.height / 1mm, side_gap: side-gap)) <shape>]
    }
    for first in (true, false) {
      [#metadata((first: first, height: measure(header(first)).height / 1mm)) <header>]
    }
  }
} else {
  for (p, sheet) in plan.pages.enumerate() {
    if p > 0 { pagebreak() }
    place(top + left, header(p == 0))
    for entry in sheet.articles {
      let shape = shapes.at(entry.shape)
      if sheet.articles.any(other => other.y < entry.y and other.x < entry.x + entry.width and other.x + other.width > entry.x) {
        place(top + left, dx: entry.x * 1mm, dy: (entry.y - 2) * 1mm,
          line(length: entry.width * 1mm, stroke: 0.6pt + muted))
      }
      place(top + left, dx: entry.x * 1mm, dy: entry.y * 1mm)[
        #context {
          let actual = measure(article(shape))
          assert(actual.height / 1mm <= entry.height + 0.02, message: "Article height changed")
          assert(actual.width / 1mm <= entry.width + 0.02, message: "Article width changed")
          [#metadata((
            id: shape.article, page: counter(page).get().first(),
            x: here().position().x / 1mm, y: here().position().y / 1mm,
            width: actual.width / 1mm, height: actual.height / 1mm,
          )) <placed>]
          article(shape)
        }
      ]
    }
    place(bottom + left, block(width: 190mm)[
      #rule()
      #v(1mm)
      #grid(columns: (1fr, auto), meta([#strong[THE AGENT TIMES] / № #text(issue.number)]),
        text(font: "Arial", size: 8pt, weight: "bold", fill: accent, str(p + 1)))
    ])
    // Non-floating placements do not advance the flow; this anchors the page.
    box(height: 1pt)
  }
}
