#set page(
  paper: "a4",
  margin: (x: 9.8mm, top: 8mm, bottom: 10.5mm),
  numbering: "1",
  number-align: right + bottom,
)
#set text(
  font: "PT Serif",
  lang: "ru",
  size: 8pt,
  kerning: true,
)
#set par(
  justify: true,
  leading: 0.52em,
  spacing: 0.58em,
)
#set columns(gutter: 3.2mm)

#let ink = luma(12)
#let muted = luma(48)
#let rule() = line(length: 100%, stroke: (paint: luma(42), thickness: 0.32pt))
#let heavy-rule() = line(length: 100%, stroke: (paint: ink, thickness: 0.82pt))
#let vrule() = rect(width: 0.35pt, height: 100%, fill: muted, stroke: none)
#let meta(body, size: 6.1pt, weight: "regular", fill: ink) = text(
  font: "PT Serif",
  size: size,
  weight: weight,
  tracking: 0.035em,
  fill: fill,
  body,
)
#let article-meta(label, score, size: 5.9pt) = meta(
  [#text(label) #h(1fr) #text(score)],
  size: size,
  weight: "bold",
)
#let article-source(name, url) = block(breakable: false)[
  #v(1.1mm)
  #meta([ИСТОЧНИК / #link(url)[#text(name)]], size: 5.45pt, fill: muted)
]
#let text-copy(value) = text(value)

#show link: set text(fill: muted)


#grid(
  columns: (1fr, auto, 1fr),
  align: (left, center, right),
  [#meta([СМУК / РЕДАКЦИЯ])],
  [#meta([#text("NXXX, 2026.09.27, A,001")], weight: "bold")],
  [#align(right)[#meta([#text("ПОГОДА / RESEARCH / AGENTS / CS.AI / CS.CL")])]],
)
#v(1.3mm)
#heavy-rule()
#v(0.8mm)
#align(center)[#text(font: "PT Serif", size: 34pt, weight: "bold", fill: ink)[#text("THE AGENT TIMES")]]
#v(0.7mm)
#grid(
  columns: (1fr, 1.4fr, 1fr),
  align: (left, center, right),
  [#meta([#text("VOL. I / № 2026-W39")])],
  [#meta([#text("2026.09.27")], weight: "bold")],
  [#align(right)[#meta([ЦЕНА ВЫПУСКА: 0 ₽])]],
)
#v(0.9mm)
#rule()
#v(2.8mm)


#v(1mm)
#grid(
  columns: (2.15fr, 1fr),
  gutter: 0mm,
  [#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 92.0/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 21.7pt, weight: "bold", fill: ink, hyphenate: false)[#text("SkillOpt: контролируемая оптимизация навыков агентов в текстовом пространстве")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Авторы предлагают обучать навыки агента как внешнее состояние замороженной модели: отдельная модель-оптимизатор вносит ограниченные правки в документ навыка, принимая их только при строгом улучшении валидации.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Frontier language models are increasingly deployed as agents, from single-prompt callers to multi-step execution harnesses with tools, files, and verifiers. In such settings, domain adaptation is no longer only about model weights or prompts: it also requires improving the procedures by which the agent gathers evidence, calls tools, follows domain conventions, and formats outputs.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Agent skills provide a natural interface for this procedural adaptation: a skill is a portable natural-language artifact that packages procedures, domain heuristics, tool policies, output constraints, and failure modes, letting a frozen agent adapt through external text.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("If the recurring object of adaptation is the agent’s procedure, the skill document itself should be trainable. Yet weight adaptation is often unavailable for closed frontier models and expensive for open ones, while manually written or one-shot skills are brittle under a target domain or harness.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Recent systems convert execution experience into reusable textual artifacts—distilling trajectory lessons, refining skill folders via failure analysis, building domain-specific skill libraries, or optimizing prompts from trajectory feedback —but leave open a more basic question: if skills are the adaptation layer, how should they be optimized? Our key idea is to treat skill editing as a controllable domain-adaptation process, with the skill document as the external state, an additional…")
]
  #v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, style: "italic", fill: ink)[#text("«Frontier language models are increasingly deployed as agents, from single-prompt callers to multi-step execution harnesses with tools, files, and verifiers.»")]
]
#v(1.2mm)
#rule()
  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2605.23904")

]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 86.35/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 12.399999999999999pt, weight: "bold", fill: ink, hyphenate: false)[#text("SAM 3: сегментация изображений и видео по концептуальным подсказкам")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Новая модель SAM 3 объединяет детекцию, сегментацию и трекинг объектов в изображениях и видео на основе текстовых или визуальных подсказок-концепций.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("We present Segment Anything Model (SAM) 3, a unified model that detects, segments, and tracks objects in images and videos based on concept prompts, which we define as either short noun phrases (e.g., “yellow school bus”), image exemplars, or a combination of both. Promptable Concept Segmentation (PCS) takes such prompts and returns segmentation masks and unique identities for all matching object instances. To advance PCS, we build a scalable data engine that produces a high-quality dataset with 4M unique concept labels, including hard negatives, across images and videos.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Our model consists of an image-level detector and a memory-based video tracker that share a single backbone. Recognition and localization are decoupled with a presence head, which boosts detection…")
]
  #v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, style: "italic", fill: ink)[#text("«We present Segment Anything Model (SAM) 3, a unified model that detects, segments, and tracks objects in images and videos based on concept prompts, which we define as either short noun phrases (e.g., “yellow school bus”), image exemplars, or a combination of both.»")]
]
#v(1.2mm)
#rule()
  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2511.16719")

  #v(2.4mm)
  #rule()
]]],
)
#v(3.2mm)
#rule()
#v(1.7mm)
#meta([КОРОТКО / ЧТО ЕЩЁ В НОМЕРЕ], size: 6.2pt, weight: "bold")
#v(1.2mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 3.2mm,
  [#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 86.3/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 10.799999999999999pt, weight: "bold", fill: ink, hyphenate: false)[#text("AuK: открытая фундаментальная модель для генерации и редактирования речи")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Открытая модель объединяет генерацию и редактирование речи через инструкции на естественном языке и аудиоконтекст; обучена на ~3,03 млрд пар и 1,95 млн часов наблюдений.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("We introduce AuK, an open-source foundational model that unifies speech generation and editing through a common interface of natural-language instructions and audio context. To support this broad capability set, we construct approximately 3.03 billion instruction--audio instances and 1.95 million hours of effective supervision across five task families: speech generation,…")
]

  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2609.08936")

  #v(2.4mm)
  #rule()
]], [#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 86.0/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 10.799999999999999pt, weight: "bold", fill: ink, hyphenate: false)[#text("Atria Dawn Preview: агентная языковая модель для научных и инженерных задач")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Препринт arXiv описывает базовую агентную модель Atria Dawn Preview, обученную через Verifiable Experience Pipeline, и кейс человеко-ИИ-сотрудничества на 769 записях задач от 56 участников.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("As AI agents become participants in the development of their successors, they reshape both the production of intelligence and the role of human researchers. We introduce Atria Dawn Preview, a foundation agentic language model designed for scientific research and engineering workflows, with the goal of expanding the frontier of agent productivity in the real world. This model…")
]

  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2609.15818")

  #v(2.4mm)
  #rule()
]]
)

#v(1.8mm)
#heavy-rule()
#v(1.1mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([ПОЛОС В ВЫПУСКЕ], weight: "bold") #v(0.8mm) 10],
  [#meta([ОТОБРАНО МАТЕРИАЛОВ], weight: "bold") #v(0.8mm) 11],
  [#meta([ОСНОВНОЙ ФОКУС], weight: "bold") #v(0.8mm) #text("RESEARCH / STUDIES")],
)


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("RESEARCH / STUDIES")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 2 / #text("RESEARCH / STUDIES")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("RESEARCH / STUDIES")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 0mm,
  [#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 86.35/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 11.6pt, weight: "bold", fill: ink, hyphenate: false)[#text("SAM 3: сегментация изображений и видео по концептуальным подсказкам")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Новая модель SAM 3 объединяет детекцию, сегментацию и трекинг объектов в изображениях и видео на основе текстовых или визуальных подсказок-концепций.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("We present Segment Anything Model (SAM) 3, a unified model that detects, segments, and tracks objects in images and videos based on concept prompts, which we define as either short noun phrases (e.g., “yellow school bus”), image exemplars, or a combination of both. Promptable Concept Segmentation (PCS) takes such prompts and returns segmentation masks and unique identities for all matching object instances. To advance PCS, we build a scalable data engine that produces a high-quality dataset with 4M unique concept labels, including hard negatives, across images and videos.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Our model consists of an image-level detector and a memory-based video tracker that share a single backbone. Recognition and localization are decoupled with a presence head, which boosts detection accuracy. SAM 3 doubles the accuracy of existing systems in both image and video PCS, and improves previous SAM capabilities on visual segmentation tasks. We open source SAM 3 along with our new Segment Anything with Concepts (SA-Co) benchmark for promptable concept segmentation.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("1 Introduction")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("The ability to find and segment anything in a visual scene is foundational for multimodal AI, powering applications in robotics, content creation, augmented reality, data annotation, and broader sciences. The SAM series (Kirillov et al. 2023; Ravi et al. 2024) introduced the promptable segmentation task for images and videos, focusing on Promptable Visual Segmentation (PVS) with points, boxes or masks to segment a single object per prompt.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("While these methods achieved a breakthrough, they did not address the general task of finding and segmenting all instances of a concept appearing anywhere in the input (e.g., all “cats” in a video).")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("To fill this gap, we present SAM 3, a model that achieves a step change in promptable segmentation in images and videos, improving PVS relative to SAM 2 and setting a new standard for Promptable Concept Segmentation (PCS). We formalize the PCS task (§2) as taking text and/or image exemplars as input, and predicting instance and semantic masks for every single object matching the concept, while preserving object identities across video frames (see Figure 1). To focus on recognizing atomic visual concepts, we constrain text to simple noun phrases (NPs) such as “red apple” or “striped cat”.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("While SAM 3 is not designed for long referring expressions or queries requiring reasoning, we show that it can be straightforwardly combined with a Multimodal Large Language Model (MLLM) to handle more complex language prompts.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Consistent with previous SAM versions, SAM 3 is fully interactive, allowing users to resolve ambiguities by adding refinement prompts to guide the model towards their intended output.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Our model (§3) consists of a detector and a tracker that share a vision encoder (Bolya et al. 2025). The detector is a DETR-based (Carion et al. 2020) model conditioned on text, geometry, and image exemplars. To address the challenge of open-vocabulary concept detection, we introduce a separate presence head to decouple recognition and localization, which is especially effective when training with challenging negative phrases. The tracker inherits the SAM 2 transformer…")
]
  #v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, style: "italic", fill: ink)[#text("«We present Segment Anything Model (SAM) 3, a unified model that detects, segments, and tracks objects in images and videos based on concept prompts, which we define as either short noun phrases (e.g., “yellow school bus”), image exemplars, or a combination of both.»")]
]
#v(1.2mm)
#rule()
  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2511.16719")

  #v(2.4mm)
  #rule()
]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 86.3/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 11.6pt, weight: "bold", fill: ink, hyphenate: false)[#text("AuK: открытая фундаментальная модель для генерации и редактирования речи")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Открытая модель объединяет генерацию и редактирование речи через инструкции на естественном языке и аудиоконтекст; обучена на ~3,03 млрд пар и 1,95 млн часов наблюдений.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("We introduce AuK, an open-source foundational model that unifies speech generation and editing through a common interface of natural-language instructions and audio context. To support this broad capability set, we construct approximately 3.03 billion instruction--audio instances and 1.95 million hours of effective supervision across five task families: speech generation, content editing, enhancement and separation, paralinguistic editing, and acoustic editing.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("AuK combines a multimodal large language model for semantic conditioning, an VAE jointly trained on speech, general audio, and music for acoustic conditioning, and a hybrid rectified-flow Transformer that performs dual-stream MMDiT blocks followed by unified single-stream DiT blocks for generation. Training begins with generation-only warm-up and proceeds to joint generation--editing pre-training. We then apply complementary post-training strategies: human-feedback preference optimization for open-ended editing and reward-based reinforcement learning for speech generation.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("To reduce inference cost, we further distill the model with consistency initialization and task-routed Decoupled DMD. The resulting AuK-Flash performs 4-step inference without classifier-free guidance and achieves a 4.5 wall-clock speedup over the full model under matched conditions. Experiments demonstrate leading performance on zero-shot and instruction-controlled speech generation and general instruction-guided editing, while remaining competitive on signal-level restoration tasks. We release both the source code and model weights to support reproducibility and further research.")
]
  #v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, style: "italic", fill: ink)[#text("«We introduce AuK, an open-source foundational model that unifies speech generation and editing through a common interface of natural-language instructions and audio context.»")]
]
#v(1.2mm)
#rule()
  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2609.08936")

  #v(2.4mm)
  #rule()
]]],
 )



#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("RESEARCH / STUDIES")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 3 / #text("RESEARCH / STUDIES")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("RESEARCH / STUDIES")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 0mm,
  [#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 86.0/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 11.6pt, weight: "bold", fill: ink, hyphenate: false)[#text("Atria Dawn Preview: агентная языковая модель для научных и инженерных задач")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Препринт arXiv описывает базовую агентную модель Atria Dawn Preview, обученную через Verifiable Experience Pipeline, и кейс человеко-ИИ-сотрудничества на 769 записях задач от 56 участников.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("As AI agents become participants in the development of their successors, they reshape both the production of intelligence and the role of human researchers. We introduce Atria Dawn Preview, a foundation agentic language model designed for scientific research and engineering workflows, with the goal of expanding the frontier of agent productivity in the real world. This model is trained via a Verifiable Experience Pipeline that connects tool-mediated interactions to executable environments and externally verified outcomes.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Across 16 benchmarks spanning real-world research, engineering, and digital work, Atria Dawn Preview is competitive with frontier agents and achieves the highest reported score on five of them. Beyond standalone performance, we examine the real research-and-development process behind this model as a case study of human--AI collaboration, analyzing 769 task records from 56 participants together with agent logs. When asked to evaluate completed tasks under comparable conditions, participants rated about one-third of completed AI-assisted tasks as infeasible without AI.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("More strikingly, agents frequently propose methods and implement revisions, while humans retain most final decisions and guide exploration through judgment and feedback. These observations indicate a shift from task-level execution to project-level partnership, with human effort concentrating on what is worth pursuing and how evidence should guide research. Progress toward more autonomous AI research must therefore advance both the capacity for discovery and the capacity for meaningful human oversight, preserving accountable human authority over the risks and direction of continued development.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Comments: 23 pages, 10 figures, this https URL Subjects: Artificial Intelligence (cs.AI) Cite as: arXiv:2609.15818 [cs.AI] (or arXiv:2609.15818v2 [cs.AI] for this version) Focus to learn more arXiv-issued DOI via DataCite")
]
  #v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, style: "italic", fill: ink)[#text("«As AI agents become participants in the development of their successors, they reshape both the production of intelligence and the role of human researchers.»")]
]
#v(1.2mm)
#rule()
  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2609.15818")

  #v(2.4mm)
  #rule()
]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#block(width: 100%, breakable: true)[
  #article-meta("RESEARCH / STUDIES", "SCORE 86.0/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 11.6pt, weight: "bold", fill: ink, hyphenate: false)[#text("Realtime-Venus: полнодуплексная система взаимодействия с асинхронным делегированием")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Две модели по 9B — Omni для аудио-визуального и Audio для речевого диалога — работают в единой причинной временной шкале с двухконтурным рантаймом, где фоновое рассуждение и выполнение инструментов идут асинхронно.")]
]
  #v(1.3mm)
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Natural interaction in digital and physical environments requires continuous perception and timely responses. Spoken dialogue relies on acoustic and linguistic cues, while video interaction also requires grounding the conversation in evolving visual context. We present Realtime-Venus, a proactive full-duplex interaction system with two separately trained 9B models: Realtime-Venus-Omni for audio-visual interaction and Realtime-Venus-Audio for spoken interaction.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Each model serves as a complete conversational frontend, integrating continuous perception, conversational control, and native speech generation through a shared causal timeline for user inputs, model outputs, and delegation events. A dual-loop runtime coordinates live interaction with background reasoning and tool execution. Foreground interaction continues while Realtime-Venus-Harness executes tasks asynchronously and returns results for integration into the ongoing dialogue.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Both models follow a common post-training recipe combining offline understanding, proactive full-duplex trajectories, and delegation workflows. Among the evaluated online models, Realtime-Venus-Omni achieves the highest scores on six of eight video benchmarks, including StreamingBench (70.2%), OVO-Bench (64.7%), and Daily-Omni (81.3%). Across eight audio understanding and spoken question answering benchmarks, Realtime-Venus-Audio leads the compared models on MMAU (78.0%), MMAU-Pro (63.2%), Llama Questions (83.8%), and Speech CMMLU (67.8%), while matching the best VoiceBench AlpacaEval score of 4.81.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("On Full-Duplex-Bench v1.5, Realtime-Venus-Audio responds to 75% of user interruptions and achieves continuation rates of 97%, 88%, and 86% under backchannels, other-directed speech, and background speech, respectively, exceeding Gemini 3.1 Live and GPT-4o on all three continuation metrics.")
]
  #v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, style: "italic", fill: ink)[#text("«Natural interaction in digital and physical environments requires continuous perception and timely responses.»")]
]
#v(1.2mm)
#rule()
  #article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2609.13814")

  #v(2.4mm)
  #rule()
]]],
 )
#v(3mm)
#heavy-rule()
#v(1.3mm)
#meta([РЕДАКЦИОННЫЕ ВЫВОДЫ], size: 5.7pt, weight: "bold")
#v(1.2mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 0mm,
  [#meta([#text("Atria Dawn Preview: агентная языковая модель для научных и инженерных задач")], size: 5.4pt, weight: "bold") #v(0.8mm) #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Материал важен тем, что описывает не только производительность агентной модели, но и организацию процесса её создания как пример партнёрства человека и ИИ. Заявленный Verifiable Experience Pipeline связывает действия агента с проверяемыми результатами, что может влиять на воспроизводимость и оценку агентных систем. Отмеченный сдвиг к проектному партнёрству и сохранение финальных решений за человеком затрагивает вопросы надзора, ответственности и распределения ролей в исследованиях и разработке.")
]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#meta([#text("Realtime-Venus: полнодуплексная система взаимодействия с асинхронным…")], size: 5.4pt, weight: "bold") #v(0.8mm) #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Работа показывает, что полнодуплексный диалог с непрерывным аудио-визуальным восприятием и асинхронным делегированием задач может быть реализован на моделях умеренного размера (9B) и при этом конкурировать с крупными коммерческими системами по метрикам онлайн-взаимодействия. Разделение на передний интерактивный контур и фоновый контур рассуждений и инструментов — архитектурный приём, который может быть полезен для голосовых ассистентов, робототехники и интерактивных агентов, где важны и отзывчивость, и выполнение сложных задач без блокировки диалога.")
]]],
)


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("ENGINEERING / TOOLS")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 4 / #text("ENGINEERING / TOOLS")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("ENGINEERING / TOOLS")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#block(width: 100%)[
  #article-meta("ENGINEERING / TOOLS", "SCORE 80.75/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 17.2pt, weight: "bold", fill: ink, hyphenate: false)[#text("Симуляция CX-агентов до запуска: опыт Nubank на 140 млн обращений")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Nubank тестирует агентов поддержки в симуляторе Snowglobe до продакшена: корреляция с реальными оценками, рост tNPS на 36,69 пункта и SSR на 8,82 п.п.")]
]
]
#v(3mm)
#v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 11.4pt, style: "italic", fill: ink)[#text("«Customer experience (CX) agents use tools and large language models to address customer requests and guide conversational interactions with an organization's products.»")]
]
#v(1.2mm)
#rule()
#v(2.6mm)
#article-source("arXiv — AI и агенты", "https://arxiv.org/abs/2609.30137v1")
#v(2.2mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: 0mm,
  [#meta([ТЕКСТ МАТЕРИАЛА], size: 5.5pt, weight: "bold") #v(1.1mm) #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Customer experience (CX) agents use tools and large language models to address customer requests and guide conversational interactions with an organization's products. Improving these agents, especially in regulated industries, is difficult: they must detect intent, follow complex operational policies and use tools reliably. Manual end-to-end testing offers limited coverage, while live experiments expose customers to failures that can erode trust.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("We present a hypothesis-driven simulation workflow for screening candidate CX agents before deployment. Synthetic customers react to agent responses and simulated tool outputs enable multi-step agentic workflows without invoking production backends. We use the Snowglobe simulator on Nubank's Card Delivery agent and its expanded successor, Card Management - Nubank's highest-volume chat-support agent in Brazil. Across 4 deployed versions, simulated and production version-level binary evaluator scores show high correlation.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Simulation-guided iteration increased transactional net promoter score (tNPS) by 36.69 points in a live A/B test. We also screened open-weight configurations in over 16,000 simulated conversations. In a subsequent live A/B test, the selected model increased self-service rate (SSR) by 8.82 percentage points to the highest level observed at Nubank, with no statistically significant change in tNPS.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Simulation made broad exploration of models, reasoning settings, and prompts feasible without customer exposure, enabling production improvements that would have been impractical to pursue through live experimentation alone.")
]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[
    #meta([РЕДАКЦИОННЫЙ КОНСПЕКТ], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Материал описывает подход к проверке агентов клиентского опыта (CX) до вывода в продакшен с помощью симуляции. Проблема: такие агенты должны распознавать намерение, соблюдать сложные операционные политики и надёжно использовать инструменты; ручное сквозное тестирование даёт ограниченное покрытие, а живые эксперименты подвергают клиентов сбоям и подрывают доверие. Авторы предлагают workflow гипотезно-ориентированной симуляции: синтетические клиенты реагируют на ответы агента, а смоделированные выходы инструментов позволяют отрабатывать многошаговые агентные сценарии без обращения к продакшен-бэкендам.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Симулятор Snowglobe применён к агенту Card Delivery в Nubank и его расширенному преемнику Card Management — самому высоконагруженному чат-агенту поддержки в Бразилии. На четырёх развёрнутых версиях оценки бинарного эвалуатора на уровне версии в симуляции и в продакшене показали высокую корреляцию. Итерации под руководством симуляции увеличили транзакционный net promoter score (tNPS) на 36,69 пункта в живом A/B-тесте. Также проверены конфигурации открытых моделей более чем в 16 000 симулированных диалогов.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("В последующем живом A/B-тесте выбранная модель повысила self-service rate (SSR) на 8,82 процентного пункта до самого высокого уровня, наблюдавшегося в Nubank, без статистически значимого изменения tNPS. Симуляция сделала широкий перебор моделей, настроек рассуждения и промптов выполнимым без воздействия на клиентов.")
]
    #v(2mm)
    #rule()
    #v(1.2mm)
    #meta([ПОЧЕМУ ЭТО ВАЖНО], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Подход показывает, как в регулируемой и высоконагруженной среде можно безопасно отбирать и улучшать CX-агентов до контакта с клиентами. Симуляция снижает риск сбоев в живых экспериментах и позволяет масштабно исследовать модели, режимы рассуждения и промпты. Подтверждённая корреляция симулированных и продакшен-оценок на четырёх версиях и рост tNPS на 36,69 пункта в A/B-тесте, а также рост SSR на 8,82 п.п. без значимого падения tNPS, указывают на практическую ценность для команд, которые не могут позволить себе широкие живые эксперименты.")
]
  ]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[
    #meta([ОГРАНИЧЕНИЯ], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("1. Результаты получены на агентах Nubank (Card Delivery и Card Management) в Бразилии; переносимость на другие домены и рынки не показана. 2. Синтетические клиенты и смоделированные выходы инструментов могут не воспроизводить всё разнообразие реальных обращений и сбоев. 3. Корреляция оценок симуляции и продакшена измерена на четырёх развёрнутых версиях — это ограниченная выборка. 4. Метрики tNPS и SSR относятся к конкретным A/B-тестам; долгосрочные эффекты и другие бизнес-показатели не раскрыты. 5. Детали реализации симулятора Snowglobe, конфигураций моделей и промптов в тексте не приведены.")
]
    #v(2mm)
    #rule()
    #v(1.2mm)
    #meta([ИСХОДНАЯ АННОТАЦИЯ], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Customer experience (CX) agents use tools and large language models to address customer requests and guide conversational interactions with an organization's products. Improving these agents, especially in regulated industries, is difficult: they must detect intent, follow complex operational policies and use tools reliably. Manual end-to-end testing offers limited coverage, while live experiments expose customers to failures that can erode trust. We present a hypothesis-driven simulation workflow for screening candidate CX agents before deployment.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Synthetic customers react to agent responses and simulated tool outputs enable multi-step agentic workflows without invoking production backends. We use the Snowglobe simulator on Nubank's Card Delivery agent and its expanded successor, Card Management - Nubank's highest-volume chat-support agent in Brazil. Across 4 deployed versions, simulated and production version-level binary evaluator scores show high correlation. Simulation-guided iteration increased transactional net promoter score (tNPS) by 36.69 points in a live A/B test.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("We also screened open-weight configurations in over 16,000 simulated conversations. In a subsequent live A/B test, the selected model increased self-service rate (SSR) by 8.82 percentage points to the highest level observed at Nubank, with no statistically significant change in tNPS. Simulation made broad exploration of models, reasoning settings, and prompts feasible without customer exposure,…")
]
  ]],
)


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("ENGINEERING / TOOLS")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 5 / #text("ENGINEERING / TOOLS")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("ENGINEERING / TOOLS")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#block(width: 100%)[
  #article-meta("ENGINEERING / TOOLS", "SCORE 80.0/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 17.2pt, weight: "bold", fill: ink, hyphenate: false)[#text("DataFlex: единый фреймворк для динамического data-centric обучения LLM")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("DataFlex объединяет отбор сэмплов, настройку доменных смесей и перевзвешивание данных в одном фреймворке на базе LLaMA-Factory с поддержкой DeepSpeed ZeRO-3.")]
]
]
#v(3mm)
#v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 11.4pt, style: "italic", fill: ink)[#text("«Data-centric training has emerged as a promising direction for improving large language models (LLMs) by optimizing not only model parameters but also the selection, composition, and weighting of training data during optimization.»")]
]
#v(1.2mm)
#rule()
#v(2.6mm)
#article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2603.26164")
#v(1.5mm)
#columns(3)[
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Data-centric training has emerged as a promising direction for improving large language models (LLMs) by optimizing not only model parameters but also the selection, composition, and weighting of training data during optimization. However, existing approaches to data selection, data mixture optimization, and data reweighting are often developed in isolated codebases with inconsistent interfaces, hindering reproducibility, fair comparison, and practical integration. In this paper, we present DataFlex, a unified data-centric dynamic training framework built upon LLaMA-Factory.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("DataFlex supports three major paradigms of dynamic data optimization: dynamic sample selection, domain mixture adjustment, and sample reweighting, while remaining fully compatible with the original LLaMA-Factory training workflow. Instead of introducing an external pipeline, DataFlex provides extensible trainer abstractions and modular algorithm components, enabling it to serve as a drop-in replacement for standard LLM training.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Furthermore, DataFlex unifies common model-dependent operations required by data-centric methods, including embedding extraction, model inference, and gradient computation, and supports large-scale training settings such as DeepSpeed ZeRO-3. We conduct comprehensive experiments covering seven data selection algorithms, two data mixture methods, and one data reweighting method. For data selection, dynamic methods consistently outperform static full-data training on MMLU across both Mistral-7B and Llama-3.2-3B backbones.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("For data mixture, DoReMi and ODM improve both MMLU accuracy and corpus-level perplexity over default data proportions when pretraining Qwen2.5-1.5B on SlimPajama at 6B and 30B token scales. Additionally, DataFlex achieves consistent runtime improvements over original implementations. These results demonstrate that DataFlex provides an effective, efficient, and reproducible infrastructure for studying and deploying data-centric dynamic training methods for LLMs.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("1 Introduction")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("The remarkable progress of large language models (LLMs) is driven not only by advances in model architectures and optimization algorithms, but also by the scale, quality, and composition of training data.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("As LLM training increasingly relies on massive and heterogeneous corpora, data is no longer merely a static resource, but a critical factor that directly influences training efficiency, generalization, and downstream performance.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("This shift has stimulated increasing interest in data-centric training methods, which aim to optimize not only model parameters, but also the selection, composition, and weighting of training data during optimization.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Recent work has explored a diverse set of strategies along this direction.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Online methods operate within the training loop: data selection approaches such as LESS and NICE estimate sample utility via gradient-based influence or black-box optimization signals, online data mixture methods such as ODM adjust domain proportions during pretraining, and data reweighting methods modulate per-sample contributions to the training objective.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Offline methods, by contrast, compute data-centric decisions before training begins: distribution-based selection methods such as TSDS score and rank samples in an embedding space, while DoReMi derives optimized domain weights through a proxy model and applies them as a static mixture in the main training run.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Collectively, these approaches span a wide range of paradigms and design choices, forming a rapidly growing and highly active research landscape around data-centric optimization for LLM training.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("However, this diversity also leads to significant fragmentation across methods and implementations.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Most approaches are released as method-specific repositories with inconsistent interfaces, heterogeneous training and evaluation protocols, and often outdated codebases, hindering reproducibility and fair comparison under a unified experimental setting, as summarized in Table 1 and the appendix.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("As a result, despite the proliferation of algorithms, the community still lacks a unified framework that enables systematic evaluation, reproducible experimentation, and practical deployment of data-centric training methods in modern LLM pipelines.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("More fundamentally, existing methods are often designed as isolated algorithmic components rather than as part of a general data-model interaction system. In practice, many of these methods, whether online or offline, require access to model-dependent signals such as sample embeddings, inference outputs, validation feedback, and gradients. Without a unified abstraction to manage such interactions, integrating diverse data-centric training algorithms into scalable workflows remains challenging.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("This limitation becomes even more pronounced in large-scale settings, where efficiency, modularity, and compatibility with existing training infrastructures are critical.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("To address these challenges, we introduce the concept of a Data-Centric Dynamic Training System and present DataFlex as its concrete realization.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("A Data-Centric Dynamic Training System is a training infrastructure that treats data as a first-class optimization…")
]
]


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("ENGINEERING / TOOLS")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 6 / #text("ENGINEERING / TOOLS")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("ENGINEERING / TOOLS")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#block(width: 100%)[
  #article-meta("ENGINEERING / TOOLS", "SCORE 76.44/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 17.2pt, weight: "bold", fill: ink, hyphenate: false)[#text("DBA Agent автоматизировал 99,6% тикетов второй линии поддержки на 10 тысячах обращений")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Команда DBA Сбера перевела автономного агента на базе LLM в режим второй линии поддержки: за 30 дней обработано 10 182 тикета, 99,6% закрыто автоматически.")]
]
]
#v(3mm)
#v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 11.4pt, style: "italic", fill: ink)[#text("«Это четвёртая статья цикла про R&D‑исследование для небольшой команды DBA.»")]
]
#v(1.2mm)
#rule()
#v(2.6mm)
#article-source("Хабр — все публикации", "https://habr.com/ru/companies/sberbank/articles/1086740/?utm_source=habrahabr&utm_medium=rss&utm_campaign=1086740")
#v(1.5mm)
#columns(3)[
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("DBA Agent в действии: 10 тысяч тикетов и 99,6% автоматизации второй линии поддержки / Хабр Все потоки Войти 128K+ Охват за 30 дней Сбер 3,64 Оценка работодателя 538,93 Рейтинг 173 591 Подписчики Подписаться Pelmen421 вчера в 16:13 DBA Agent в действии: 10 тысяч тикетов и 99,6% автоматизации второй линии поддержки 7 мин 8.6K Блог компании Сбер Искусственный интеллект Базы данных * Кейс Привет, Хабр! Это четвёртая статья цикла про R&D‑исследование для небольшой команды DBA.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Мы начали с того, что решили упростить мониторинг парка из более чем 800 экземпляров нашей СУБД Platform V Pangolin DB (реляционная СУБД на базе PostgreSQL) с помощью доработки postgres_exporter. А потом и вовсе собрали автономный агент, который сам обрабатывает тикеты: очищает дисковое пространство, выполняет VACUUM/ANALYZE и планирует остановки БД. В этой статье расскажу, как мы продолжили тестировать гипотезу с агентом: перевели его в режим второй линии поддержки и замеряли реальные результаты.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Будут числа, примеры, использование LLM для анализа паттернов, миграция задач из Pipeliner и планы по дальнейшему R&D и превращению агента в полноценную вторую линию поддержки. Навигация по циклу: Часть 1 — доработка postgres_exporter → pangolin_exporter, исправление бага длительности транзакций. Часть 2 — автоматическое создание тикетов и ИИ‑отчёты (Monitoring_Checker_TT, Analyze_Pangolin_AI). Часть 3 — проектирование автономного агента: монолит, обработчики, лента событий, безопасность, инструкция по созданию.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Важный момент: агент — это продукт Agentic Coding: его код на 80% сгенерирован и отредактирован при помощи LLM. Поэтому повторить наш опыт могут все, кто обслуживает большие парки СУБД и интересуется оптимизацией задач через agentic coding. От концепции к реальной нагрузке Изначально автономный агент запустили в тестовых средах (более 800 баз данных) в режиме cron с периодическим сканированием тикетов — там он и продолжает работать. В первой половине мая нагрузка была невысокой, но затем мы начали постепенно включать полный цикл обработки и добавили новые оповещения, генерирующие тикеты.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Это привело к лавинообразному росту задач. Со второй половины мая до начала июня система мониторинга создала тысячи тикетов в сутки из‑за высокой фрагментации, нехватки места на дисках и плановых отключений. Агент не только выдержал нагрузку, но и показал впечатляющие результаты. Ниже сухие числа и живые примеры: 10 182 тикетов обработано за 30 дней — рост +2426% к предыдущему периоду; 99,6% автоматически закрыто (StatisticsHandler). Системный autovacuum не справлялся с фрагментацией → агент обслуживал принудительно.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Три обработчика в эксплуатации: разбор примеров StatisticsHandler, флагман VACUUM/ANALYZE StatisticsHandler — наш флагман. За месяц он закрыл 9671 тикет. Конечно, в процессе отладки мы находили и исправляли ошибки, но сейчас работает стабильно и мы не видим сбоев. Он проверяет мастер, смотрит нагрузку, находит мёртвые строки и выполняет VACUUM/ANALYZE. Мы специально не оптимизировали код, просто дали ему работать и смотрели — и он не подвёл.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Но мы всё равно на всякий случай ежедневно проверяем журналы. 📅 Результат обслуживания (тикет обезличен): Хост: db‑host-01.stands.example База: sample_db Таблиц, требующих обслуживания: 50 ✅ Нагрузка низкая (активных: 0, долгих транзакций: 0). ✅ Выполнена оптимизация. — app_schema.event_entity (dead_tup=86966, требует VACUUM ANALYZE) — app_schema.role_attribute (dead_tup=2318, требует VACUUM ANALYZE) … и ещё 30 таблиц. Все операции успешны. В идеале требуется тонкая настройка autovacuum под нагрузку.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Но на тестовых стендах, где стенды постоянно удаляются и создаются заново, агент — быстрое и эффективное решение, закрывающее проблему за минуты. DiskSpaceHandler, очистка диска с LLM‑планированием При тикетах о нехватке места агент подключается по SSH, анализирует заполнение и с помощью LLM генерирует безопасный план очистки (только разрешённые паттерны, защита системных каталогов). Затем выполняет удаление или обрезку файлов.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Автоматическая очистка журналов Pangolin (тикет обезличен): Ротация логов в /pgerrorlogs/ (версия X.X.X): оставлено последних 7 файлов, удалено 135 (было 142), освобождено ~8 360 МБ. 📊 Диагностика: занято до: 92% (8.5G), после: 3% (277M). ✅ Состояние нормализовалось. Тикет закрыт. PlannedMaintenanceHandler, плановые остановки и запуски БД Агент извлекает из текста тикета даты, хосты и тип действия, проверяет наличие согласования в комментариях, сохраняет задачу в JSON‑планировщик и в нужный момент выполняет systemctl stop/start.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Затем закрывает тикет с полным отчётом. ⚠️ Автоматическая обработка (тикет обезличен) — Хосты: vm‑host-01, vm‑host-02 — Действие: stop → start — Начало: 2026–06-02T14:30:00, Окончание: 2026–06-02T14:35:00 — Базы данных: sample_db — Согласование: approver.name [ok] ✅ Выполнена остановка БД (0.1 мин.) ✅ Выполнен запуск БД (0.1 мин.) Все операции успешны. LLM‑анализ: агент сам подсказывает, что автоматизировать дальше Мы добавили в агент еженедельную задачу — анализ открытых тикетов с помощью LLM. Модель (GigaChat) категоризирует тикеты по темам, ищет повторяющиеся паттерны и предлагает новые обработчики.")
]
]


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("NEWS / SIGNALS")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 7 / #text("NEWS / SIGNALS")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("NEWS / SIGNALS")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#block(width: 100%)[
  #article-meta("NEWS / SIGNALS", "SCORE 76.44/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 17.2pt, weight: "bold", fill: ink, hyphenate: false)[#text("Яндекс открыл веса языковой модели AliceAI-Foundation-80B-A3B-Base под лицензией Apache 2.0")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Модель обучена с нуля без весов сторонних опенсорс-моделей. Заявлено превосходство над более крупными DeepSeek-V4-Flash-Base и Nemotron-3-Super на ряде задач, а также над закрытой Alice AI LLM 235B при меньшем числе параметров.")]
]
]
#v(3mm)
#v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 11.4pt, style: "italic", fill: ink)[#text("«Сегодня мы открываем веса нашей новой модели AliceAI‑Foundation-80B‑A3B‑Base под лицензией Apache 2.0.»")]
]
#v(1.2mm)
#rule()
#v(2.6mm)
#article-source("Хабр — лучшие за неделю", "https://habr.com/ru/companies/yandex/articles/1083300/?utm_source=habrahabr&utm_medium=rss&utm_campaign=1083300")
#v(1.5mm)
#columns(3)[
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Сегодня мы открываем веса нашей новой модели AliceAI‑Foundation-80B‑A3B‑Base под лицензией Apache 2.0. Модель прошла полный цикл обучения в Яндексе с нуля: мы не использовали веса сторонних опенсорс‑моделей. Её создание — ещё один шаг к нашей единой рассуждающей модели (ЕРМ), на базе которой будут развиваться агентские возможности Алисы AI.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("В претрейн‑замерах новая модель обходит более крупные DeepSeek‑V4-Flash‑Base и Nemotron-3-Super на многих задачах — от фактологических и экспертных вопросов до математики и кода, — а на сложных задачах IMO AnswerBench и LiveCodeBench лидирует среди сравниваемых открытых претрейнов. Нашу предыдущую закрытую Alice AI LLM 235B она превосходит по фактологическим знаниям, математике, программированию и работе с длинным контекстом — при почти втрое меньшем общем числе параметров и примерно в семь раз меньшем числе активных.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Недавно наши коллеги открыли претрейн Alice AI Search (кстати, он тоже обучен без применения весов опенсорс‑моделей) и рассказали, как устроена модель быстрых ответов Алисы на Поиске. Сегодня мы подхватим у них эстафетную палочку и расскажем о большом обновлении датасета, который лежал в основе обучения обеих моделей.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Также продолжим историю из декабрьского техрепорта Alice AI LLM. Тогда обучение начиналось с весов Qwen3-235B‑A22B, но в этот раз мы обучали модель полностью с нуля. Благодаря накопленному командой опыту весь путь к релизу этой модели занял около полугода. За это время мы пересобрали корпус, перебрали архитектурные решения, подобрали гиперпараметры и добавили данные для рассуждений и агентских взаимодействий.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("За итоговыми скорами стоит много экспериментов, и нам хочется рассказать о них подробно. Поэтому вместе с весами мы публикуем большой технический отчёт: от пайплайнов подготовки данных и протоколов оценки до стабилизации обучения и scaling laws. Для ключевых решений приводим абляционные эксперименты и разбираем подходы, от которых пришлось отказаться. Вклад обновлённого корпуса, архитектуры и гиперпараметров проверили в серии обучений с нуля — по 2 трлн токенов каждое.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Отдельная большая часть отчёта посвящена тому, как измерять качество претрейнов и почему это сложно. Результат базовой модели может сильно зависеть от примеров в промпте, а правильное решение сложной задачи — появляться лишь в одной из многих попыток. Мы подробно рассказываем, как выбирали протоколы замеров, строили бенчмарки, проверяли автоматическую оценку и выясняли, какие метрики позволяют предсказать качество после дообучения. Вместе с весами открываем два фактологических бенчмарка — WikiWebFacts и HardMultiQA с акцентом на русскоязычный контекст — и протоколы их оценки.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Некоторые результаты оказались неожиданными. Loss на отложенной части корпуса плохо предсказывал, какая модель будет сильнее на целевых бенчмарках. После пересчёта гиперпараметров по scaling laws обучение «взорвалось»: MoE‑активации начали расти, а затем резко подскочил loss. Пришлось разбираться, ошиблись ли мы с прогнозом или новые гиперпараметры выявили проблему в процессе обучения. Рецепт аугментаций, который помогал при инициализации из опенсорс‑моделей, пришлось переработать для более длинного претрейна.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("А обучения сложным рассуждениям оказалось недостаточно для агентских навыков: добавление взаимодействий с инструментами уже в претрейн улучшило агентские бенчмарки после посттрейна.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Мы подробно рассказываем, как устроены пайплайны, какие данные мы используем, что меняли в экспериментах и почему остановились на этих решениях. Если вы выбираете основу для посттрейна в своём продукте или обучаете собственные претрейны, надеемся, наши опыт и модель сэкономят вам время и дадут идеи для экспериментов.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Приятного погружения! И осторожно: длительное чтение отчёта может вызвать любовь к обучению и оценке претрейнов.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Содержание")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("1. Основные результаты")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Ниже сравниваем нашу модель с открытыми претрейнами Qwen3.5–35B‑A3B‑Base, GLM-4.5-Air‑Base (106B‑A12B), Nemotron-3-Super-120B‑A12B‑Base и DeepSeek‑V4-Flash‑Base (284B-13B), а также с нашей предыдущей Alice AI LLM 235B Base релиза октября 2025 года. Мы сравниваем свой претрейн со всеми доступными претрейн‑моделями такого же класса, показывающими сильные результаты. Тем не менее у нашей модели меньше общих и активных параметров, чем у всех участников сравнения, кроме Qwen: у него меньше общих параметров и столько же активных.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Все результаты нашей модели получены на финальном чекпоинте после reasoning‑стадии претрейна. Агентские навыки проверяем отдельно после SFT — об этом рассказываем в разделе 7.1.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Мы используем и привычные бенчмарки на факты, образование, математику, код и длинный контекст, и более сложные математические и кодовые задачи. Для последних используем метрики pass@k: они показывают, способна ли модель найти правильное решение хотя бы в одной из k попыток. Полную методологию оценки подробно описываем в разделе 2. Здесь приводим результаты и основные выводы по каждой группе задач.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("1.1 Знания и базовые навыки")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Все замеры в этом разделе проведены во внутренней инфраструктуре замеров. Инференс в фреймворке vLLM с temperature = 0 для всех моделей. Жирным выделен победитель в каждой строке, подчёркиванием — второе место.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Таблица 1")
]
]


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("ENGINEERING / TOOLS")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 8 / #text("ENGINEERING / TOOLS")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("ENGINEERING / TOOLS")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#block(width: 100%)[
  #article-meta("ENGINEERING / TOOLS", "SCORE 75.2/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 17.2pt, weight: "bold", fill: ink, hyphenate: false)[#text("Prime Agent: открытый harness для длинногорizontных агентных задач")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Открытый harness с постоянным IPython REPL, рекурсивными субагентами и Continual Harness. Заявлен рост ARC-AGI-3 RHAE Best@1 с 30% до 95,5%.")]
]
]
#v(3mm)
#v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 11.4pt, style: "italic", fill: ink)[#text("«Language models are sequential processors, but long-horizon agency requires external information and computation beyond model weights and active context.»")]
]
#v(1.2mm)
#rule()
#v(2.6mm)
#article-source("Hugging Face Daily Papers", "https://arxiv.org/abs/2608.23552")
#v(1.5mm)
#columns(3)[
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Language models are sequential processors, but long-horizon agency requires external information and computation beyond model weights and active context.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Prime Agent is an open-source harness for long-horizon evaluation and coding-agent workflows.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("A persistent IPython REPL follows the Recursive Language Model abstraction for programmatic context processing and test-time compute, while Continual Harness preserves histories, memories, skills, prompts, and subagent specifications across trajectories.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Recursive subagents coordinate through direct agent-to-agent communication, and the Agents View lets humans inspect and manage daemon-backed sessions.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Prime Agent standardizes execution, recovery, verification, and resource accounting while leaving strategy construction to the model.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("This low-friction, expressive membrane prevents harness failures from becoming model failures and pushes measurement toward the model’s true maximal underlying capability.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Prime Agent raises ARC-AGI-3 RHAE Best@1 from 30% to 95.5% and matches or exceeds native and popular harnesses across long-context coding, GPU-kernel generation, emulator construction, and autonomous nanoGPT speedruns.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("On Factorio, we find refinement allows for continuous technology progression and dedicated subagents enable parallelized work.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Code is available at")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("1 Introduction")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("A strong language model on its own does not have the full capabilities of a computer.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("An LLM is a bounded sequential processor whose next decision can use only state information exposed in its weights and active context.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("A harness supplies the missing computational substrate that allows for external actions via tool-calls.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("These external actions also include information management beyond prior knowledge stored in the model weights. Context management was first enabled by agentic compaction, the process by which a model selectively analyzes its own context to reduce tokens while keeping essential information.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("However, the full information state has grown beyond the weights and token context.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Imagined as a state information cache (Figure 2), model weights are L0, active context is L1, a persistent REPL and recursive subagents form L2, and disk-backed history, memories, and skills form L3.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("This makes the system more von Neumann-like: the model can read, transform, and write addressable state outside the instruction currently being generated.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("This perspective makes expressivity the key property of a harness.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Rather than encode one workflow, an expressive harness exposes primitives from which the model constructs programs, subagents, and feedback loops at inference time.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Recursive Language Models (RLMs) make context and recursive invocation programmable; Continual Harness makes prompts, subagents, skills, and memories revisable from the trajectory history.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Lastly, we enable large-scale coordination and orchestration of multi-agent swarms through direct agent-to-agent communication.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("These components let a fixed model use information management and test-time compute to expand its reachable strategy set.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Prime Agent is designed first as a standardized harness for long-horizon evaluation.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("The most popular metric of which is score at a fixed expenditure, such as cost/tokens and time, or, especially for long horizon, score at practical plateau, which allows us to analyze the shape of performance over time.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("The harness is the membrane through which the model observes and acts on the world.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("A model should fail an evaluation because the task exceeds its capability, not because the harness dropped state, restricted useful actions, miscounted resources, or terminated prematurely.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Prime Agent therefore combines standardized, reliable execution with a low-friction and expressive interface for programmatic tools, information management, and swarm management.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("This lets the model fully use its test-time compute, pushing measured performance toward its true maximal underlying capability rather than the limitations of its harness.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Prime Agent jointly manages information and computation.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Information management moves state across L1–L3 through programmatic context processing, compaction, persistent histories, and revisable memories.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Computation management allocates test-time compute to programs, tool calls, reusable skills, and parallel recursive subagents.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Direct agent-to-agent communication connects the two, routing information across distributed computation so the swarm can coordinate dynamically rather than follow a fixed graph.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("These communication links also let humans inspect, message, attach to, and intervene in subagent sessions without following every exchange.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Together, these interactions produce retained trajectories that improve future computation and can train later model generations.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("We present Prime Agent, an open-source harness for long-horizon model evaluation and coding-agent workflows. Prime Agent integrates information and computation management across active context, persistent programmatic execution, recursive subagents, and retained histories, memories, and reusable skills, connected through direct agent-to-agent and human-agent communication. Its Agents View provides a visual interface…")
]
]


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text("ENGINEERING / TOOLS")])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 9 / #text("ENGINEERING / TOOLS")], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text("ENGINEERING / TOOLS")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#block(width: 100%)[
  #article-meta("ENGINEERING / TOOLS", "SCORE 70.44/100")
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: 17.2pt, weight: "bold", fill: ink, hyphenate: false)[#text("MCP-сервер Т-Инвестиций: как собрать Telegram-ассистента и торгового робота на ИИ-агентах")]
]
#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text("Разработчик публичного API Т-Инвестиций показывает, как подключить MCP-сервер брокера к Hermes Agent и n8n: ассистент в Telegram, ночная расстановка тейк-профитов и вечерняя ребалансировка с подтверждением сделок.")]
]
]
#v(3mm)
#v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: 11.4pt, style: "italic", fill: ink)[#text("«Недавно мы запустили MCP-сервер, позволяющий ИИ-агентам взаимодействовать с Т-Инвестициями: искать подходящие бумаги, анализировать рынок и портфель клиента.»")]
]
#v(1.2mm)
#rule()
#v(2.6mm)
#article-source("Хабр — все публикации", "https://habr.com/ru/companies/tbank/articles/1086714/?utm_source=habrahabr&utm_medium=rss&utm_campaign=1086714")
#v(1.5mm)
#columns(3)[
  #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("ИИ-агенты в инвестициях: собираем Telegram-ассистента и торгового робота на MCP Т-Инвестиций / Хабр Все потоки Войти 64K+ Охват за 30 дней Т-Банк 4,1 Оценка работодателя 281,65 Рейтинг 119 898 Подписчики Подписаться AlekseyKab 12 часов назад ИИ-агенты в инвестициях: собираем Telegram-ассистента и торгового робота на MCP Т-Инвестиций Простой 15 мин 5K Блог компании Т-Банк Программирование * Искусственный интеллект Туториал Привет, Хабр! Я Алексей Кабанов, разработчик в команде публичного API Т-Инвестиций.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Недавно мы запустили MCP-сервер, позволяющий ИИ-агентам взаимодействовать с Т-Инвестициями: искать подходящие бумаги, анализировать рынок и портфель клиента. Расскажу, как можно построить автоматизацию на основе ИИ-агентов с использованием нашего MCP-сервера. Еще недавно, чтобы автоматизировать даже несложный торговый алгоритм, приходилось писать собственный скрипт: Python, API брокера, cron и обработка ошибок на все случаи жизни. Профессиональные торговые системы существовали и раньше, но для частного инвестора порог входа оставался высоким.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Сейчас между LLM и брокерским API появился стандартный слой — MCP, Model Context Protocol: модель может сама получить состояние портфеля, посмотреть стакан, выставить или отменить заявку, а вам достаточно описать задачу человеческим языком. У Т-Инвестиций есть публичный MCP-сервер, и эта статья о том, как его использовать. Клиентом может быть что угодно: ИИ-агент вроде Hermes Agent, платформа автоматизации вроде n8n, десктопный ассистент, IDE.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Разберем, чем эти подходы различаются и как они работают с MCP, что умеет сервер, а затем соберем два работающих примера: личного ассистента в Telegram на Hermes Agent, который по ночам расставляет тейк-профиты; торгового робота в n8n, который каждый вечер ребалансирует счет между фондом денежного рынка и ОФЗ — с подтверждением сделок в Telegram. Оба примера можно повторить: нужен установленный Docker и три токена — бесплатный API-ключ Google AI Studio, токен Telegram-бота и токен Т-Инвестиций.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("ИИ-агенты и платформы автоматизации: в чем разница ИИ-агент — программа, в центре которой стоит большая языковая модель, наделенная инструментами, контекстом и циклом принятия решений. Классический цикл выглядит так: Пользователь, расписание или событие формулируют задачу на естественном языке. LLM рассуждает над ней и решает, какой инструмент вызвать и с какими аргументами. Получает результат вызова как «наблюдение» и продолжает рассуждение. Повторяет, пока не сочтет задачу решенной, — и отвечает текстом. Ключевое свойство агента — автономность в рамках задачи.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Мы говорим: «Проверь, есть ли у меня бумаги без тейк-профита, и расставь их», а каким маршрутом из вызовов инструментов агент к этому придет — его решение. Плюсы: гибкость, работа с незапланированными ситуациями, нулевой порог входа — не нужно программировать. Минусы: недетерминированность, стоимость токенов, галлюцинации и сложность аудита «а что он там натворил». К агентам в широком смысле относятся и фреймворки-шлюзы вроде Hermes Agent, и агентные узлы внутри других систем. Платформы автоматизации, в числе которых n8n, появились задолго до моды на LLM.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Их суть — визуальный конструктор детерминированных сценариев: триггер (расписание, вебхук, сообщение) → цепочка узлов-действий → ветвления и циклы. Каждый workflow — граф, который выполняется одинаково из раза в раз, с историей исполнений, логами, повторами при ошибках. Сильные стороны: предсказуемость, наблюдаемость и готовые интеграции с сотнями сервисов. Слабая — негибкость: любое дополнительное действие, не предусмотренное автором, требует правки сценария. Граница между классами стирается на глазах: в n8n давно есть узел AI Agent, который встраивает LLM с инструментами и памятью прямо в workflow.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Получается гибрид: детерминированный каркас из триггеров и проверок, внутри которого работают агентные блоки.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Критерий ИИ‑агент Платформа автоматизации Логика Решает LLM, маршрут вызовов не фиксирован Жесткий граф узлов, задан автором Интерфейс Естественный язык Визуальный редактор Предсказуемость Средняя: на одних и тех же входных данных план выполнения может различаться Высокая: один набор данных интерпретируется всегда в один и тот же набор выходных данных Изменение поведения Переформулировать промпт Перестроить workflow Наблюдаемость История вызовов инструментов и LLM История исполнений по каждому узлу Стоимость Токены LLM на каждый запуск Детерминированные узлы почти бесплатны, LLM — только там, где добавили сами Когда выбирать Диалог, разнородные задачи, исследования Регулярные регламенты, критичные к надежности процессы Model Context Protocol — открытый стандарт, представленный Anthropic в конце 2024 года и ставший общим интерфейсом между LLM-приложениями и внешними системами.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Протокол — JSON-RPC поверх stdio (для локальных серверов) или HTTP (для удаленных). В основе стандарта три примитива: tools — функции, которые модель может вызвать, передав параметры; resources — данные, которые сервер может отдать по запросу; prompts — готовые шаблоны задач. До MCP каждая пара «приложение <-> сервис» требовала собственной интеграции — классическая проблема N*M. С MCP сервер пишется один раз, а подключается к любому совместимому…")
]
]


#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text("2026.09.27")])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([ЦИТАТЫ ВЫПУСКА])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА 10 / РЕДАКЦИОННАЯ ПОДБОРКА], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 23pt, weight: "bold", fill: ink)[#text("Цитаты выпуска")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: 3.2mm,
  [#block(breakable: false)[
  #meta([#text("RESEARCH / STUDIES")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("SkillOpt: контролируемая оптимизация навыков агентов в текстовом пространстве")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Frontier language models are increasingly deployed as agents, from single-prompt callers to multi-step execution harnesses with tools, files, and verifiers.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Hugging Face Daily Papers")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("RESEARCH / STUDIES")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("Atria Dawn Preview: агентная языковая модель для научных и инженерных задач")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«As AI agents become participants in the development of their successors, they reshape both the production of intelligence and the role of human researchers.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Hugging Face Daily Papers")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("ENGINEERING / TOOLS")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("DataFlex: единый фреймворк для динамического data-centric обучения LLM")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Data-centric training has emerged as a promising direction for improving large language models (LLMs) by optimizing not only model parameters but also the selection, composition, and weighting of training data during optimization.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Hugging Face Daily Papers")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("ENGINEERING / TOOLS")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("Prime Agent: открытый harness для длинногорizontных агентных задач")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Language models are sequential processors, but long-horizon agency requires external information and computation beyond model weights and active context.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Hugging Face Daily Papers")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#block(breakable: false)[
  #meta([#text("RESEARCH / STUDIES")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("SAM 3: сегментация изображений и видео по концептуальным подсказкам")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«We present Segment Anything Model (SAM) 3, a unified model that detects, segments, and tracks objects in images and videos based on concept prompts, which we define as either short noun phrases (e.g., “yellow school bus”), image…»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Hugging Face Daily Papers")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("RESEARCH / STUDIES")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("Realtime-Venus: полнодуплексная система взаимодействия с асинхронным делегированием")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Natural interaction in digital and physical environments requires continuous perception and timely responses.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Hugging Face Daily Papers")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("ENGINEERING / TOOLS")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("DBA Agent автоматизировал 99,6% тикетов второй линии поддержки на 10 тысячах…")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Это четвёртая статья цикла про R&D‑исследование для небольшой команды DBA.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Хабр — все публикации")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("ENGINEERING / TOOLS")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("MCP-сервер Т-Инвестиций: как собрать Telegram-ассистента и торгового робота на…")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Недавно мы запустили MCP-сервер, позволяющий ИИ-агентам взаимодействовать с Т-Инвестициями: искать подходящие бумаги, анализировать рынок и портфель клиента.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Хабр — все публикации")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#block(breakable: false)[
  #meta([#text("RESEARCH / STUDIES")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("AuK: открытая фундаментальная модель для генерации и редактирования речи")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«We introduce AuK, an open-source foundational model that unifies speech generation and editing through a common interface of natural-language instructions and audio context.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Hugging Face Daily Papers")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("ENGINEERING / TOOLS")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("Симуляция CX-агентов до запуска: опыт Nubank на 140 млн обращений")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Customer experience (CX) agents use tools and large language models to address customer requests and guide conversational interactions with an organization's products.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("arXiv — AI и агенты")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]#block(breakable: false)[
  #meta([#text("NEWS / SIGNALS")], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text("Яндекс открыл веса языковой модели AliceAI-Foundation-80B-A3B-Base под лицензией…")]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text("«Сегодня мы открываем веса нашей новой модели AliceAI‑Foundation-80B‑A3B‑Base под лицензией Apache 2.0.»")]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text("Хабр — лучшие за неделю")], size: 5.3pt, fill: muted)
  #v(2.8mm)
]]],
)
#v(3mm)
#heavy-rule()
#v(1.3mm)
#meta([РЕДАКЦИОННЫЕ ВЫВОДЫ], size: 5.7pt, weight: "bold")
#v(1.2mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 0mm,
  [#meta([#text("Prime Agent: открытый harness для длинногорizontных агентных задач")], size: 5.4pt, weight: "bold") #v(0.8mm) #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Материал важен для инженерии агентных систем: он предлагает отделить надёжность harness от возможностей самой модели и стандартизировать исполнение, восстановление, верификацию и учёт ресурсов. Если заявленные результаты подтвердятся, такой подход может заметно повысить измеряемую производительность на длинногорizontных задачах и упростить воспроизводимость оценок. Практическая ценность — открытый код и применимость к кодингу, генерации GPU-ядер, эмуляторам и автономным экспериментам.")
]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#meta([#text("MCP-сервер Т-Инвестиций: как собрать Telegram-ассистента и торгового робота на…")], size: 5.4pt, weight: "bold") #v(0.8mm) #block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Материал показывает практический путь снижения порога входа в автоматизацию частных инвестиций: MCP превращает брокерский API в набор инструментов, доступных LLM, поэтому вместо собственного скрипта с cron и обработкой ошибок достаточно описать задачу словами. Для инженеров это готовый пример интеграции MCP-клиентов (Hermes Agent, n8n) с реальным финансовым API, включая нетривиальные детали — сертификаты Минцифры, пересчет штук в лоты, таймауты торговых инструментов.")
]
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  #text("Для команд, делающих агентные продукты, ценен разбор границы между недетерминированным агентом и детерминированным workflow и предложенная лестница сценариев с human-in-the-loop как компромиссом между автономностью и контролем.")
]]],
)
