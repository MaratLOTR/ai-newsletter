# The Agent Times: сбор материалов

MVP работает на стандартной библиотеке Python и сохраняет данные в SQLite.
Для production-качества можно установить зависимости из `requirements.txt`;
без них остаются рабочие резервные реализации.
Он не требует Telegram-аккаунта: публичные каналы читаются через страницы
`https://t.me/s/<channel>`.

## Локальная проверка

```text
python3 -m unittest discover -s tests -v
python3 -m pipeline.main collect
python3 -m pipeline.main build
```

После установки optional-зависимостей проверка безопасности:

```text
python3 -m pip_audit
```

Результаты появляются в `output/issues/`, база — в `data/newsletter.sqlite3`.
Команда `build` также собирает газетную версию выпуска: исходник Typst
сохраняется как `output/issues/latest.typ`, а PDF — как
`output/pdf/the-agent-times.pdf`. Для сборки PDF используется уже установленный
в системе `typst`; установка зависимостей проектом не выполняется.
Формат результата с демонстрационными данными зафиксирован в
[`examples/sample-issue-output.md`](examples/sample-issue-output.md).

## Секреты

Опционально задаются в окружении:

```text
DEEPSEEK_API_KEY
DEEPSEEK_MODEL
OPENALEX_API_KEY
HF_TOKEN
```

По умолчанию используется модель `deepseek-flash`. Без ключа DeepSeek
используется детерминированный резервный рейтинг; это
удобно для тестов, но для редакционного выпуска следует задать API-ключ.

## Сервер

Файлы `Dockerfile` и `docker-compose.yml` предназначены для запуска на
сервере. Сборка образа в текущем рабочем окружении намеренно не выполняется.
