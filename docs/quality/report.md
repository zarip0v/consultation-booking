# Отчёт о проверках

## КТ-3

| Проверка | Как воспроизвести |
|---|---|
| Формат, линтер, типизация | `ruff format --check src`, `ruff check src tests scripts`, `mypy src` |
| Бизнес-логика и HTTP | `coverage run --source=src -m unittest discover -s tests -v` |
| Покрытие | `coverage report --fail-under=70` и `coverage report --include='*/src/store.py' --fail-under=80` |
| Секреты | Gitleaks по истории Git |
| Зависимости приложения | Только стандартная библиотека Python. Базовый образ проверяется отдельно |
| Поставка | Workflow публикует digest, журнал сборки и smoke |

[Матрица требований](../requirements/traceability.md) · [ПСИ](../acceptance/psi.md)
