# Вызовы API

Версия cp2. [OpenAPI](../../api/openapi.json) · [демо-скрипт](../../scripts/demo.py).

Пути версионированы префиксом /v1. Учебный токен определяется настройкой стенда.
Время окна возвращается в UTC. Все ошибки прикладного API содержат строковое поле error.

```bash
curl -H 'Authorization: Bearer demo-a' http://127.0.0.1:8080/v1/slots
curl -X POST -H 'Authorization: Bearer demo-a' -H 'Content-Type: application/json' \
  -d '{"slot_id":1}' http://127.0.0.1:8080/v1/bookings
```

Для проверки отмены и конфликта запустите `python3 scripts/demo.py`.
