# Веб-ориентированные информационные системы

| Ветка | Что сделано |
|---|---|
| [`hw-01`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-01) | Справочники клубов и аудиторий, [ТЗ на запись к преподавателям](tz.md) |
| [`hw-02`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-02) | Управление клубами, фильтры и поиск мероприятий |
| [`hw-03`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-03) | Запросы PostgreSQL, теги, отзывы и проверка параллельной записи |
| [`hw-04`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-04) | Отмена записи, свободные места, миграция тегов и гонка за аудиторию |
| [`hw-05`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-05) | Личные записи, смена пароля, ограничение входа и журнал админки |
| [`hw-06`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-06) | Доступ к мероприятиям, страницы клубов, фильтр на семь дней и Lighthouse |
| [`hw-07`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-07) | Регистрация, редактирование мероприятий и список участников |
| [`hw-08`](https://github.com/dydyvany11-max/web-ois-01-2026/tree/hw-08) | Обновление мест и счётчика зрителей через SSE |

Отчёты и результаты проверок практик 3–8 находятся в `docs/hw-NN.md` соответствующих веток.

Для практик 1 и 2 выполните команды из папки `api` в окружении Python 3.13 или новее.

```bash
python -m pip install .
python -m uvicorn app.main:app
```

Документация API открывается по адресу `http://127.0.0.1:8000/docs`.

Для практики 3 скопируйте `.env.example` в `.env`, запустите `docker compose up -d db` и выполните `make db-schema db-seed` на новой базе.

Для практик 4–8 скопируйте `.env.example` в `.env`, выполните `docker compose up -d --build`, затем `make migrate db-seed`. Веб-интерфейс практик 6–8 открывается по адресу `http://localhost:3000`.

[Репозиторий курса](https://github.com/konstantinakseonovtgu/web-ois-01-2026)
