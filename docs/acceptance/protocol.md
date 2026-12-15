# Протокол испытаний

15 декабря 2026 года, локальный Docker-стенд Colima (Linux/arm64, Docker 29.5.2). Контейнер ограничен 2 CPU и 2 ГБ. Использован отдельный том с синтетическими окнами. Версии образов приведены в [журнале digest](evidence/images.txt). Время начала указано в [журнале прогона](evidence/acceptance.log).

| ПСИ | Фактический результат | Статус | Доказательство |
|---|---|---|---|
| AT-001 | Список 200, запись 201, окно скрыто | PASS | [Прогон](evidence/acceptance.log), [HTTP-тесты](evidence/quality.log) |
| AT-002 | Чужая отмена 404, своя 204, окно снова свободно | PASS | [Прогон](evidence/acceptance.log) |
| AT-003 | В 20 парах получены 201 и 409 | PASS | [HTTP-тесты](evidence/quality.log) |
| AT-004 | Получены 401 и 413 | PASS | [Прогон](evidence/acceptance.log) |
| AT-005 | При отсутствии схемы БД получен 503. В демо записаны метод, код и время | PASS | [HTTP-тесты](evidence/quality.log), [журнал API](evidence/service.log) |
| AT-006 | 200 успешных запросов, p95 22.329 мс | PASS | [Измерения](evidence/load.json) |
| AT-007 | Бронь пережила рестарт и восстановилась за 4 с. SQLite integrity_check — ok | PASS | [Прогон](evidence/acceptance.log) |
| AT-008 | Проверены ID образа КТ-3, health и сохранение записи в обе стороны | PASS | [Прогон](evidence/acceptance.log) |
| AT-009 | Ruff, mypy и тесты прошли. Покрытие 87% и 100%. Trivy: 0 CRITICAL и 47 HIGH, в том числе 0 с доступной исправленной версией. | ОТКРЫТО | [Проверки](evidence/quality.log), [аудит](evidence/image-audit.json) |
| AT-010 | Строка 409 содержит метод и длительность; токены отсутствуют | PASS | [Журнал API](evidence/service.log) |

Функциональная приёмка пройдена. Для окончательной приёмки нужны триаж находок образа и подтверждение GitHub CI/CD на сдаваемых тегах.
