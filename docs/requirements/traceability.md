# Матрица требований

Версия cp2.

| Требование | Компонент / схема | Проверка |
|---|---|---|
| US-001, AC-001/002 | Handler, Store.available, D-02 | test_booking_cancel_and_ownership, test_invalid_and_expired_slots |
| US-002, AC-003–005 | Handler, Store.book, D-03/04 | test_booking_cancel_and_ownership, test_concurrent_booking, test_invalid_and_expired_slots |
| US-003, AC-006–008 | Handler, Store.cancel, D-02/03 | test_booking_cancel_and_ownership |
| NFR-001 | UNIQUE(slot_id), D-03/04, ADR-002 | test_concurrent_booking, 20 пар |
| NFR-002 | Bearer, условие DELETE по владельцу, D-02 | test_booking_cancel_and_ownership |
| NFR-003 | Dockerfile и Compose, D-02, ADR-001/003 | CI Compose и scripts/demo.py |
| NFR-004 | Handler.read_slot_id, D-02/04, ADR-003 | test_invalid_and_expired_slots для лимита; p95 запланировано |
| NFR-005 | SQLite и том, D-02/03, ADR-002 | Повторное открытие файла в test_booking_cancel_and_ownership; полный перезапуск и restore запланированы |
| NFR-006 | Handler.respond, D-02 | Просмотр журнала при демо |
| NFR-007 | GitHub Actions, D-02, ADR-001 | CI для публикуемого SHA |

Проверки сценариев MVP перечислены в [ПСИ](../acceptance/psi.md).
