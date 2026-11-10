// Общая типографика макета THE AGENT TIMES; генератор встраивает её в выпуск.
#let ink = rgb("#191919")
#let muted = rgb("#545454")
#let accent = rgb("#963F32")
#let hairline = 0.4pt + rgb("#8A8A8A")

#let meta(body, fill: muted, weight: "regular", size: 7pt) = text(
  font: "PT Sans", size: size, fill: fill, weight: weight, tracking: 0.035em, body,
)

#set document(title: "THE AGENT TIMES", author: "THE AGENT TIMES")
#set page(
  paper: "a4",
  margin: (x: 10mm, top: 9mm, bottom: 13mm),
  footer: context [
    #line(length: 100%, stroke: hairline)
    #v(1.5mm)
    #grid(columns: (1fr, auto),
      meta([THE AGENT TIMES / № #text(issue-id)]),
      meta([#counter(page).display("1")], weight: "bold", fill: ink),
    )
  ],
)
#set text(font: "PT Serif", lang: "ru", size: 9.8pt, fill: ink, kerning: true)
#set par(justify: true, leading: 0.55em, spacing: 0.7em)
#show link: set text(fill: muted)

#let rule(heavy: false) = line(length: 100%, stroke: if heavy { 1.1pt + ink } else { hairline })

#let label(body) = block(above: 0pt, below: 2mm, sticky: true)[
  #meta(body, fill: accent, weight: "bold", size: 7.5pt)
]

#let headline(body, size: 17pt) = block(above: 0pt, below: 2.2mm, sticky: true)[
  #set par(justify: false, leading: 0.1em)
  #text(size: size, weight: "bold", hyphenate: false, body)
]

#let deck(body) = block(above: 0pt, below: 3.5mm, sticky: true)[
  #set par(justify: false, leading: 0.42em)
  #text(size: 10.5pt, body)
]

#let article-source(name, url) = block(above: 2mm, below: 0pt, breakable: false)[
  #set par(justify: false, leading: 0.3em)
  #meta([Источник: #if url != "" { link(url, text(name)) } else { text(name) }])
]

#let running-head(section) = [
  #grid(columns: (1fr, auto, 1fr),
    meta([#text(issue-date)]),
    meta([THE AGENT TIMES], weight: "bold", fill: ink),
    align(right, meta(section)),
  )
  #v(1.5mm)
  #rule()
  #v(4mm)
]
