# Portfolio Site (FastAPI)
Готовый стартовый сайт-портфолио для Python backend engineer: услуги, кейсы, о себе и контакты.
## 1) Установка
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
## 2) Запуск
```bash
uvicorn main:app --reload
```
Открой: http://127.0.0.1:8000
## 3) Что поменять под себя
- В файле `main.py` обнови `PROFILE`:
  - имя
  - Telegram / WhatsApp
  - email
  - GitHub / LinkedIn
- В `templates/projects.html` замени демо-кейсы на свои проекты.
- При желании обнови стиль в `static/css/style.css`.
## 4) Деплой
Можно задеплоить на Render, Railway или VPS.

## 5) AI-чат на сайте (опционально)

Включение: задай переменную окружения **OPENAI_API_KEY** (ключ не попадает в браузер — запросы идут на `/api/chat` на сервере).

```bash
export OPENAI_API_KEY="sk-..."
# опционально:
export OPENAI_MODEL="gpt-4o-mini"
uvicorn main:app --reload --port 8001
```

Без ключа кнопка **AI / KI** всё равно видна; при отправке сообщения покажется подсказка добавить ключ на сервер.

Файлы: `static/js/chat.js`, стили в `static/css/style.css`, эндпоинт `POST /api/chat` в `main.py`.

### Передача диалога в Telegram

Без настройки: кнопка открывает Telegram с **готовым текстом** (история из виджета).

Чтобы **дублировать** диалог себе в Telegram автоматически, создай бота через [@BotFather](https://t.me/BotFather), возьми токен и свой `chat_id` (напиши боту `/start`, затем узнай id через `@userinfobot` или `getUpdates`), затем:

```bash
export TELEGRAM_BOT_TOKEN="123456:ABC..."
export TELEGRAM_ADMIN_CHAT_ID="your_numeric_chat_id"
```

Эндпоинт: `POST /api/chat/handoff` (вызывается кнопкой в виджете).
