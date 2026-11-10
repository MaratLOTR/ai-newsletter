// Две редакционные полосы на существующем тестовом материале.
// typst compile ai_newspaper_demo_full/layout-prototype.typ output/pdf/layout-prototype.pdf
#let ink = rgb("#191919")
#let muted = rgb("#545454")
#let accent = rgb("#963F32")
#let hairline = 0.4pt + rgb("#8A8A8A")
#let gap = 4mm
#let issue-date = [27 СЕНТЯБРЯ 2026]

#let meta(body, fill: muted, weight: "regular", size: 7pt) = text(
  font: "PT Sans", size: size, fill: fill, weight: weight, tracking: 0.035em, body,
)

#set document(title: "THE AGENT TIMES — макет двух полос", author: "THE AGENT TIMES")
#set page(
  paper: "a4",
  margin: (x: 10mm, top: 9mm, bottom: 13mm),
  footer: context [
    #line(length: 100%, stroke: hairline)
    #v(1.5mm)
    #grid(
      columns: (1fr, auto),
      meta([THE AGENT TIMES / № 2026-W39]),
      meta([#counter(page).display("01")], weight: "bold", fill: ink),
    )
  ],
)
#set text(font: "PT Serif", lang: "ru", size: 9.8pt, fill: ink, kerning: true)
#set par(justify: true, leading: 0.55em, spacing: 0.7em)
#show link: set text(fill: muted)

#let rule(heavy: false) = line(
  length: 100%,
  stroke: if heavy { 1.1pt + ink } else { hairline },
)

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

#let source(id) = block(above: 1.8mm, below: 0pt, breakable: false)[
  #set par(justify: false, leading: 0.3em)
  #meta([Источник: #link("https://arxiv.org/abs/" + id)[arXiv:#id]], size: 7pt)
]

#let subhead(body) = block(above: 0pt, below: 2mm, sticky: true)[
  #set par(justify: false, leading: 0.2em)
  #text(size: 12pt, weight: "bold", hyphenate: false, body)
]

#let brief(topic, title, body, id, size: 15pt) = [
  #label(topic)
  #headline(title, size: size)
  #body
  #source(id)
]

#let running-head(section) = [
  #grid(
    columns: (1fr, auto, 1fr),
    meta(issue-date),
    meta([THE AGENT TIMES], weight: "bold", fill: ink),
    align(right, meta(section)),
  )
  #v(1.5mm)
  #rule()
  #v(4mm)
]

// ПЕРВАЯ ПОЛОСА
#grid(
  columns: (1fr, auto),
  meta([ЕЖЕНЕДЕЛЬНИК ОБ ИИ И РАЗРАБОТКЕ], weight: "bold", fill: ink),
  meta([№ 2026-W39]),
)
#v(1.2mm)
#rule(heavy: true)
#v(1.2mm)
#align(center)[
  #set par(leading: 0pt, spacing: 0pt)
  #text(size: 37.5pt, weight: "bold", tracking: -0.035em)[THE AGENT TIMES]
]
#v(1mm)
#grid(
  columns: (1fr, auto),
  meta([AI / AGENTS / ENGINEERING / RESEARCH], fill: ink),
  meta(issue-date, weight: "bold", fill: ink),
)
#v(1.8mm)
#rule(heavy: true)
#v(4mm)

#grid(
  columns: (2fr, 1fr),
  gutter: gap,
  [
    #label([ГЛАВНАЯ ТЕМА / АГЕНТНЫЕ СИСТЕМЫ])
    #headline([SkillOpt: как обучать навыки агента], size: 27pt)
    #deck([Модель остаётся замороженной. Меняется документ навыка — и только после проверки результата.])

    #grid(
      columns: (1fr, 1fr),
      gutter: gap,
      [
        Работа описывает SkillOpt — контролируемый оптимизатор навыков агентов в текстовом пространстве. Идея в том, что навык следует «обучать» как внешнее состояние замороженного агента, применяя ту же дисциплину воспроизводимости, что и при #box[оптимизации весов.]

        Отдельная модель-оптимизатор превращает оценённые прогоны в ограниченные операции добавления, удаления и замены в едином документе навыка. Правка принимается только если она строго улучшает оценку на отложенной валидации.

        Для стабильности используются текстовый бюджет «скорости обучения», буфер отклонённых правок и эпохальные медленные и метаобновления. На этапе развёртывания дополнительные вызовы модели не требуются.
      ],
      [
        Авторы сообщают, что на шести бенчмарках, семи целевых моделях и трёх средах исполнения SkillOpt показал лучший или равный результат во всех 52 оценённых сочетаниях модели, бенчмарка и среды.

        На GPT-5.5 прирост средней точности без навыка составил +23,5 пункта в прямом чате, +24,8 внутри агентного цикла Codex и +19,1 внутри Claude Code.

        Эксперименты по переносу показывают, что оптимизированные артефакты навыков сохраняют ценность при переносе между масштабами моделей, средами Codex и Claude Code и на близкий математический бенчмарк без дополнительной оптимизации.

        Если заявленные результаты подтвердятся, это даст инженерам способ системно улучшать навыки агентов без дообучения модели и без дополнительных вызовов на этапе развёртывания.
      ],
    )

    #v(3mm)
    #rule()
    #v(2mm)
    #label([ПРИНЦИП МЕТОДА])
    #block[
      #set par(justify: false, leading: 0.15em)
      #text(size: 18pt, weight: "bold")[Новая правка —\ новый раунд валидации.]
    ]
    #v(2mm)
    #set par(justify: false)
    Подход переносит практики воспроизводимой оптимизации из области весов в область текстовых навыков агентов.
    #source("2605.23904")
  ],
  block(stroke: (left: hairline), inset: (left: gap))[
    #brief(
      [КОМПЬЮТЕРНОЕ ЗРЕНИЕ],
      [SAM 3: поиск объектов по концепциям],
      [
        Модель обнаруживает, сегментирует и отслеживает объекты на изображениях и в видео. Подсказками служат короткие фразы, примеры изображений или их комбинация.

        SAM 3 открыто опубликована вместе с бенчмарком Segment Anything with Concepts. Это основа для воспроизводимых сравнений.

        Для обучения авторы построили движок данных с 4 млн уникальных меток концепций, включая сложные негативные примеры.
      ],
      "2511.16719",
    )
    #v(4mm)
    #rule()
    #v(3mm)
    #brief(
      [РЕЧЬ И АУДИО],
      [AuK: генерация и редактирование в одной модели],
      [
        Открытая модель объединяет генерацию и редактирование речи через общий интерфейс инструкций и аудиоконтекста.

        Дистилляция до четырёх шагов инференса даёт, по данным авторов, ускорение в 4,5 раза. Исходный код и веса опубликованы.

        Модель обучена на 3,03 млрд инструкционно-аудио примеров и 1,95 млн часов эффективного наблюдения.

        Задачи включают генерацию, редактирование содержания, улучшение и разделение, паралингвистическое и акустическое редактирование.
      ],
      "2609.08936",
    )
  ],
)

#v(4mm)
#v(1fr)
#rule(heavy: true)
#v(2.5mm)
#grid(
  columns: (1fr, 1fr),
  gutter: gap,
  [
    #brief(
      [ИССЛЕДОВАНИЯ / СОТРУДНИЧЕСТВО],
      [Atria: агент как участник исследования],
      [
        В работе проанализированы 769 записей задач от 56 участников вместе с логами агентов. Агенты предлагают методы и вносят правки, а люди сохраняют большинство финальных решений и направляют исследование.
      ],
      "2609.15818",
      size: 14pt,
    )
  ],
  block(stroke: (left: hairline), inset: (left: gap))[
    #brief(
      [ИНЖЕНЕРИЯ / ИНСТРУМЕНТЫ],
      [Prime Agent: надёжная среда для длинных задач],
      [
        Открытый harness стандартизирует исполнение, восстановление, верификацию и учёт ресурсов, оставляя стратегию модели. Истории, память и навыки сохраняются между траекториями. Код доступен на GitHub.
      ],
      "2608.23552",
      size: 14pt,
    )
  ],
)
#v(4mm)

// ВНУТРЕННЯЯ ПОЛОСА
#pagebreak()
#running-head([ИНЖЕНЕРИЯ / ОБУЧЕНИЕ LLM])
#label([РАЗБОР / DATAFLEX])
#headline([Обучение начинается\ с выбора данных], size: 33pt)
#deck([
  DataFlex объединяет отбор сэмплов, настройку доменных смесей и перевзвешивание данных в одном фреймворке на базе LLaMA-Factory.
])
#v(1mm)
#rule(heavy: true)
#v(4mm)
#label([ТРИ РЫЧАГА ОПТИМИЗАЦИИ])

// Сравнение без рамок: цифры и линейки задают газетный ритм.
#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: gap,
  [
    #text(size: 44pt, fill: accent)[01]
    #v(1mm)
    #subhead([Выбор сэмплов])
    #set par(justify: false)
    Какие примеры участвуют в обучении.
  ],
  block(stroke: (left: hairline), inset: (left: gap))[
    #text(size: 44pt, fill: accent)[02]
    #v(1mm)
    #subhead([Состав смеси])
    #set par(justify: false)
    В каких пропорциях представлены домены.
  ],
  block(stroke: (left: hairline), inset: (left: gap))[
    #text(size: 44pt, fill: accent)[03]
    #v(1mm)
    #subhead([Вес сэмпла])
    #set par(justify: false)
    Насколько велик вклад каждого примера.
  ],
)
#v(4mm)
#rule()
#v(3mm)

#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: gap,
  [
    #set text(size: 10.2pt)
    #set par(leading: 0.65em)
    #subhead([Проблема совместимости])
    Авторы представляют DataFlex — унифицированный фреймворк динамического data-centric обучения больших языковых моделей, построенный на базе LLaMA-Factory.

    Методы отбора данных, оптимизации смесей и перевзвешивания сэмплов обычно реализуются в разрозненных кодовых базах с несовместимыми интерфейсами. Это затрудняет воспроизводимость, честное сравнение и практическую интеграцию.

    DataFlex поддерживает три парадигмы динамической оптимизации данных, оставаясь совместимым с исходным тренировочным процессом LLaMA-Factory.

    Фреймворк предоставляет расширяемые абстракции тренеров и модульные компоненты, позволяя заменять стандартное обучение LLM без переписывания пайплайна.
  ],
  [
    #set text(size: 10.2pt)
    #set par(leading: 0.65em)
    #subhead([Общий рабочий контур])
    Фреймворк унифицирует зависящие от модели операции: извлечение эмбеддингов, инференс и вычисление градиентов. Поддерживаются крупномасштабные режимы, включая DeepSpeed ZeRO-3.

    Для инженеров это означает возможность подключать отбор данных, настройку смесей и перевзвешивание как сменные модули без переписывания тренировочного пайплайна.

    Data-centric подходы к обучению LLM часто страдают от фрагментации: разные методы живут в несвязанных репозиториях, что мешает сравнивать их честно и переносить в продакшен. DataFlex снижает этот барьер, предлагая #box[единый интерфейс.]
  ],
  [
    #set text(size: 10.2pt)
    #set par(leading: 0.65em)
    #subhead([Результаты авторов])
    Эксперименты охватывают несколько data-centric методов.

    Динамический отбор данных стабильно превосходит статическое обучение на полном наборе данных по MMLU для Mistral-7B и Llama-3.2-3B.

    Для смесей данных DoReMi и ODM улучшают точность MMLU и перплексию на уровне корпуса относительно пропорций по умолчанию при предобучении Qwen2.5-1.5B на SlimPajama в масштабах 6B и 30B токенов.

    DataFlex также демонстрирует устойчивое ускорение по времени выполнения относительно оригинальных реализаций.

    Авторы заключают, что фреймворк даёт эффективную и воспроизводимую инфраструктуру для динамического обучения LLM.
    #source("2603.26164")
  ],
)

#v(4mm)
#v(1fr)
#rule(heavy: true)
#v(3mm)
#grid(
  columns: (1fr, 2fr),
  gutter: gap,
  [
    #label([ПРАКТИЧЕСКИЙ ВЫВОД])
    #text(size: 12pt, style: "italic")[Единый интерфейс\ вместо разрозненных\ реализаций.]
  ],
  [
    #set par(justify: false, leading: 0.25em)
    #text(size: 17pt, weight: "bold")[Отбор, смеси и веса можно подключать как сменные модули.]
    #v(2mm)
    #text(size: 9.3pt)[Заявленные улучшения на нескольких моделях и масштабах указывают на практическую ценность для команд, занимающихся предобучением и дообучением LLM.]
  ],
)
#v(1fr)
