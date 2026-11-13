# Postext в Docker

## Три макета с измеренной вместимостью

План выполнен в `codex/postext-calibrated-layouts`.
Композиции, диапазоны длины и ограничения: [CALIBRATION.md](CALIBRATION.md).

```sh
bash postext-prototype/calibrate.sh
```

Команда использует только существующий образ, без сборки и скачивания.
Результаты: `output/calibrated-layouts.pdf` (три эталонные полосы),
`output/calibrated-boundaries.pdf` (девять технических проб) и
`output/calibration-report.json` внутри `postext-prototype/`.
Автоматический выпуск работает отдельно.

## Существующий прототип

Изолированный A4-прототип THE AGENT TIMES на текущих тестовых статьях.
Postext и PDF-модуль версии 1.73.0 установлены только в образе
`newsletter-postext:1.73.0`. Основной Typst-шаблон не меняется.

## Автоматический выпуск по новым данным

Из корня репозитория:

```sh
bash postext-prototype/generate.sh
```

Команда запускает существующий сборщик в Docker, получает до 30 кандидатов,
подготавливает до 15 статей с порогом 55 и текущими рубричными лимитами,
затем передаёт новый JSON в Postext. Поддерживаются обычные параметры
сборщика, например `--days 1` или `--max-fetched 60`.
Нужны уже установленный образ `newsletter-newsletter:latest` и
`DEEPSEEK_API_KEY` в существующей конфигурации проекта.
Скрипт не устанавливает зависимости сборщика и не запускает расписание.

Результат: `output/pdf/agent-times-auto.pdf`. Промежуточные данные и тексты
сборщика сохраняются отдельно в `output/issues/postext-auto/`, готовый
Markdown в `postext-prototype/output/agent-times-auto.md`,
план полос и предупреждения — в `postext-prototype/output/auto-report.json`.
Лог сбора: `postext-prototype/output/collection.log`.

Имя итогового файла можно задать через `--name`:

```sh
bash postext-prototype/generate.sh --name gazeta-2026-11-11.pdf
bash postext-prototype/generate.sh --render-only --name "Газета 11 ноября"
```

Файл сохраняется в `output/pdf/`; расширение `.pdf` добавляется, если его
нет. Имя может содержать пробелы (в кавычках), но не путь к другой папке.
Файл с таким же именем заменяется; разные имена позволяют сохранять выпуски.

Статьи не привязаны к конкретным названиям или числам. `automatic.mjs`
пробует асимметричные, параллельные и многоярусные композиции, измеряет их
Postext и выбирает варианты без переполнений. В оценке учитываются
плотность, баланс соседних статей и повторяемость макетов. Основной кегль
не уменьшается ради размещения; длинная статья продолжается на следующей
странице. В узкой заметке подзаголовок может быть опущен, полный текст
резюме сохраняется. Короткие финальные рубрики объединяются, чтобы не
оставлять почти пустую полосу. Источники сохраняются. Пустой или некорректный выпуск не заменяет
последний успешный PDF; недостающие статьи не дополняются архивом.

Повторная вёрстка последнего JSON без сети и обращений к LLM:

```sh
bash postext-prototype/generate.sh --render-only
```

Сеть и API-ключи получает только существующий сборщик. Postext получает
папку нового выпуска только для чтения, работает без сети и ключей.
Проверки количества статей, продолжения длинного текста, защиты разметки
и сохранения предыдущего PDF:

```sh
docker compose -f postext-prototype/compose.yaml run --rm -T render node automatic.test.mjs
```

## Повторная генерация

Из корня репозитория:

```sh
docker compose -f postext-prototype/compose.yaml build --pull=false
docker compose -f postext-prototype/compose.yaml run --rm render
```

Результат: `postext-prototype/output/postext-prototype.pdf` и
`postext-prototype/output/layout-report.json`.

## Выпуск из 15 материалов

```sh
docker compose -f postext-prototype/compose.yaml build --pull=false
docker compose -f postext-prototype/compose.yaml run --rm render node render.mjs --edition
```

Результат: `postext-prototype/output/agent-times-15.pdf`, семь полос A4,
и `postext-prototype/output/edition-report.json`.
Тексты: `edition.md`; семь композиций: `edition.mjs`.
Использованы все 13 готовых материалов выпуска 2026-W46 и две архивные
статьи (SkillOpt и DataFlex) из 2026-W39. Архив отмечен на третьей полосе.
Сохранены готовые русские резюме, а заголовки сокращены для газеты.
Отдельные пояснения и цифры вынесены в боковые области.
Ссылки на все 15 разных источников остаются активными в PDF.
Для шрифтов знак рубля записан как «руб.».

Пустые родительские фреймы с `growWith` растут по высоте своих статей;
следующий ярус следует за более длинной из соседних статей.
Крупные цифры, широкие заголовки, вертикальные разделители, выноски
и разная ширина материалов меняют ритм между полосами.
Переполнения, перекрытия и отсутствующие символы останавливают сборку.

## Первый двухстраничный макет

Тексты находятся в `issue.md`, композиция и стили в `render.mjs`.
Длинные статьи сами перетекают между колонками своих фреймов;
нижние блоки второй полосы следуют за высотой основного текста.
Это первый прототип, без автоматического выбора композиции всей полосы.
Генератор прекращает работу при обнаруженном обрезании или перекрытии
текста, вместо сохранения повреждённого макета.

## Изоляция

Сеть разрешена при сборке для скачивания базового образа и npm-пакетов.
Установочные скрипты npm отключены; lock-файлы не создаются.
Рабочий контейнер запускается без сети, под пользователем `node`,
с файловой системой только для чтения, без Linux capabilities,
с `no-new-privileges`, лимитами 768 МБ RAM, 1 CPU и 64 процессов.
`/tmp` — временная память. Единственная подключённая папка хоста —
`postext-prototype/output`. `.env`, домашняя папка, Docker socket и
остальная часть репозитория в контейнер не передаются.
Контейнер удаляется после генерации; образ остаётся для повторного запуска.

## Шрифты

Используются локальные Georgia и Arial, уже имеющиеся в macOS.
Копии в `fonts/` не входят в Git; в этой рабочей копии они подготовлены.
После нового клонирования их можно скопировать без установки шрифтов:

```sh
mkdir -p postext-prototype/fonts postext-prototype/output
for family in Georgia Arial; do
  cp "/System/Library/Fonts/Supplemental/$family.ttf" "postext-prototype/fonts/$family-Regular.ttf"
  cp "/System/Library/Fonts/Supplemental/$family Bold.ttf" "postext-prototype/fonts/$family-Bold.ttf"
  cp "/System/Library/Fonts/Supplemental/$family Italic.ttf" "postext-prototype/fonts/$family-Italic.ttf"
  cp "/System/Library/Fonts/Supplemental/$family Bold Italic.ttf" "postext-prototype/fonts/$family-BoldItalic.ttf"
done
```

`metrics.mjs` предоставляет только измерение текста через уже имеющийся
`@pdf-lib/fontkit`: те же TTF-файлы используются для измерений и PDF.
Дополнительный браузер или native canvas для этого текстового прототипа
не устанавливаются. Canvas-иллюстрации этим адаптером не поддерживаются.
Русские автоматические переносы пока отключены: поставляемые Postext
словари не включают русский; `raggedLine` в отчёте отражает неровные строки.
Их нужно отдельно проработать перед использованием шаблона для публикации.
