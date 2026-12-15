# Запись на консультации

Учебный REST-сервис для записи на индивидуальные консультации.

## Контрольные точки

| Точка | Тег | Что входит |
|---|---|---|
| КТ-1 | `cp1` | [Паспорт](docs/product/brief.md), [карта историй](docs/requirements/usm.svg), [карточки](docs/requirements/stories.md), [НФТ](docs/requirements/nfr.md), [бэклог](docs/requirements/backlog.md) |
| КТ-2 | `cp2` | [Схемы](docs/architecture/README.md), ADR [001](docs/adr/ADR-001.md), [002](docs/adr/ADR-002.md), [003](docs/adr/ADR-003.md), [OpenAPI](api/openapi.json), [вызовы](docs/api/README.md), [стратегия](docs/quality/strategy.md), [матрица](docs/requirements/traceability.md), [проверки](docs/quality/baseline.md) |
| КТ-3 | `cp3` | [ПСИ](docs/acceptance/psi.md), [проверки](docs/quality/report.md), [поставка](.github/workflows/release.yml) |
| КТ-4 | `cp4` | [Протокол](docs/acceptance/protocol.md), [отчёт](docs/quality/report.md), [эксплуатация](docs/operations/runbook.md), [защита](docs/defense/demo.md) |

Точный SHA каждого снимка показывает `git rev-parse cp1^{commit} cp2^{commit} cp3^{commit} cp4^{commit}`. CI описан в [workflow](.github/workflows/checks.yml).

## Запуск и демонстрация

Для запуска нужны Docker Compose и Python 3.13. Если Compose установлен как отдельная команда, замените `docker compose` на `docker-compose`.

```bash
cp .env.example .env
docker compose up --build -d
curl --fail --retry 10 --retry-all-errors http://127.0.0.1:8080/health
python3 scripts/demo.py
docker compose logs api
docker compose down
```

Демо прочитает список, создаст бронь, покажет конфликт и ошибку валидации, проверит права на отмену и освободит окно. При первом запуске создаются три будущих тестовых окна. `docker compose down` сохраняет том. Для повторного прогона со свежими окнами можно использовать отдельно названный Compose-проект с новым томом.

Для локального запуска без Docker:

```bash
STUDENT_A_TOKEN=demo-a STUDENT_B_TOKEN=demo-b SEED_DEMO=1 python3 -m src.service
```

В другом терминале запустите `python3 scripts/demo.py`. Тесты запускаются командой `python3 -m unittest discover -s tests -v`. Исполняемая часть использует стандартную библиотеку Python. Учебные учётные записи заданы в [.env.example](.env.example).

## Вклад в проект

Индивидуальный проект. Материалы и результаты проверки перечислены по тегам в таблице выше.
