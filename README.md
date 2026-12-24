# TaskFlow — Task Manager

Учебный проект Flask + SQLite: JWT-аутентификация, Kanban-доска, Drag-and-Drop,
административный список пользователей, фоновые уведомления и необязательная интеграция LLM.

## Возможности
- Регистрация и вход с выдачей JWT.
- API с заголовком `Authorization: Bearer <token>`.
- Канбан: Todo / In Progress / Done.
- Fetch API и откат карточки при ошибке сохранения.
- Repository Pattern для доступа к SQLAlchemy.
- Фоновые уведомления в `notifications.log`.
- ИИ-подсказка по задачам In Progress (настраивается через LLM_API_KEY).
- PyTest и логирование.

## Запуск (Python 3.10+)
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # Windows; на macOS/Linux используйте cp
python app.py
```
Откройте http://127.0.0.1:5000/login. При первом запуске создаётся учебный администратор
`admin@example.com` с паролем `ChangeMe123!`. Задайте ADMIN_PASSWORD в .env ДО первого запуска, чтобы установить собственный пароль.
Не используйте значения по умолчанию вне локальной демонстрации. Для production не используйте
значения секретов по умолчанию и добавьте механизм смены пароля.

## Тестирование
```bash
pytest -v
```
Тесты используют отдельную временную SQLite-базу и не затрагивают рабочую БД.

## ИИ
Скопируйте `.env.example` в `.env`, задайте `LLM_API_KEY`, `LLM_BASE_URL` и `LLM_MODEL`.
Переменные окружения должны быть экспортированы в процесс запуска (или загружены вашим
менеджером окружения). Без ключа сервис показывает прозрачное сообщение и локальную
эвристику, не выдавая её за ответ модели.

## Сборка Windows EXE
```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --name TaskFlow ^
  --add-data "templates;templates" ^
  --add-data "static;static" app.py
```
Готовый файл появится в `dist/TaskFlow.exe`. База данных создаётся рядом с приложением
(путь можно переопределить через `TASK_MANAGER_DATA`). Перед распространением проверьте
сборку на чистой Windows-системе. Секреты и ключ LLM задавайте через окружение, не вшивайте
их в exe. Для macOS/Linux используйте разделитель `:` в `--add-data`.

## Архитектура
- `routes` — HTTP-маршруты (в данном учебном варианте сгруппированы в `app.py`).
- `repositories.py` — операции SQLAlchemy.
- `services/` — уведомления и LLM.
- `models.py` — ORM-модели.
- `templates/`, `static/` — Jinja2, CSS и JavaScript.
- `tests/` — API-тесты.

## API
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/tasks`
- `POST /api/tasks`
- `PUT /api/tasks/<id>`
- `DELETE /api/tasks/<id>`
- `POST /api/ai/advice`
- `GET /api/admin/users` (только администратор)

## Ограничения учебной версии
Для учебной демонстрации используется SQLite и поток на каждое уведомление.
Для production рекомендуется очередь задач (Celery/RQ), миграции БД, CSRF/refresh-token
стратегия для браузерного клиента, rate limiting, полноценное управление администраторами,
смена пароля, secure cookie/BFF-подход и аудит безопасности.
