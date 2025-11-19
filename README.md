# MAX Compassion Loop

Рабочий набор из трёх слоёв для трека «Добрый бот»:

- `backend/` — FastAPI + SQLModel сервис с каталогом задач, расчётом Pulse и REST API.
- `application/` — мини‑приложение (Vite + React) для демонстрации UX пульса.
- `bot/` — новый webhook-сервис для MAX, который ведёт пользователя через онбординг и вызывает бэкенд.
- `Трек_.pdf` — исходный кейс, лежит в корне для удобства.

## Архитектура

```
MAX Bot Webhook (bot/) ─┐
                        │ HTTP (X-MAX-BOT-TOKEN)
Backend API (backend/) ─┼─ SQLite (данные задач + пользователи)
                        │
Mini-app (application/) ┘
```

- **API**: `/api/v1/users`, `/api/v1/pulse/{id}`, `/api/v1/tasks`, `/api/v1/assignments` (используются ботом).
- **Bot webhook**: `/bot/webhook` — принимает события MAX, проверяет токен и возвращает ответы/кнопки.
- **Сейверы**: `backend/app/data/tasks.json` и `bot/app/models.py` описывают стартовые сущности и состояние диалогов.

## Подготовка окружения

### 1. Backend
```powershell
cd backend
python -m pip install -r requirements.txt
$env:PYTHONPATH='backend'; uvicorn app.main:app --reload
```
- Переменные (`backend/.env`):
  ```env
  MAX_BOT_TOKEN=local-demo          # будет проверяться на каждом REST-запросе
  DB_URL=sqlite:///./compassion.db
  ```
- При старте создаётся база SQLite и грузится каталог задач.

### 2. Mini-app 
```powershell
cd application
npm install
npm run dev
```
- Настройки (`application/.env`):
  ```env
  VITE_API_BASE=http://localhost:8000/api/v1
  VITE_MAX_BOT_TOKEN=local-demo
  ```
- Билд `npm run build` складывает файлы в `application/dist`, которые backend автоматически отдаёт по `/miniapp` (если скопировать папку в `backend/app/static`).

### 3. Bot webhook
```powershell
cd bot
python -m pip install -r requirements.txt
$env:PYTHONPATH='bot'; uvicorn app.main:app --port 8010 --reload
```
- Настройки (`bot/.env`):
  ```env
  BOT_TOKEN=your-max-token
  BACKEND_BASE_URL=http://localhost:8000/api/v1
  BACKEND_TOKEN=local-demo
  STATE_DB_URL=sqlite:///./bot_state.db
  MAX_API_BASE_URL=https://platform-api.max.ru
  LONG_POLL_TIMEOUT=25
  LONG_POLL_LIMIT=50
  LONG_POLL_RETRY_DELAY=5.0
  ```
- MAX будет слать события на `https://<ваш-домен>/bot/webhook`. Перед подключением не забудьте разместить сервис за публичным HTTPS и прописать токен в кабинете MAX (раздел «Этап 3. Создание чат-бота» по [инструкции](https://dev.max.ru/docs/maxbusiness/connection)).

#### Long Polling (без вебхука)
Если нет публичного HTTPS, можно слушать события через long polling API MAX:

```powershell
cd bot
python -m pip install -r requirements.txt   
set BOT_TOKEN=ваш-проектный-токен
set MAX_API_BASE_URL=https://platform-api.max.ru   
python -m app.poller
```

Скрипт `app/poller.py` каждые ~25 секунд вызывает `GET /updates`, превращает события в локальные `MaxUpdate` и отвечает через `POST /messages`. Маркер (offset) хранится в памяти, поэтому на проде процесс лучше держать системным сервисом (systemd, supervisord) и рестартовать при сбое.

## Диалоговая логика бота

1. `/start` или первое сообщение — бот создаёт сессию, просит город → интересы → формат → свободное окно (15–240 мин).
2. После завершения онбординга бот отправляет payload на `POST /api/v1/users/` и сразу зовёт `GET /api/v1/pulse/{id}`.
3. Доступные команды:
   - `пульс` — свежие рекомендации с причинами выдачи.
   - `задачи` — активности по городу пользователя.
   - `help` — справка.
4. Состояния сохраняются в `bot_state.db`, поэтому можно продолжить диалог после перезапуска.

Формат ответа сейчас универсальный (`{"messages": [{"text": "..."}]}`) — это удобно для локальной отладки. В боевой среде можно заменить возврат на явный вызов MAX API из `DialogManager` (класс `BackendClient` легко расширяется; см. `bot/app/services/backend.py`).

## Токены и безопасность

- **Вебхук**: сервис ждёт заголовок `X-MAX-BOT-TOKEN`. Значение берётся из `BOT_TOKEN` — если оно не совпадает, запрос отклоняется (401). Это соответствует требованиям MAX Business для секретов вебхука.
- **Обращение к бэкенду**: бот передаёт `BACKEND_TOKEN` в заголовке `X-MAX-BOT-TOKEN`, что даёт единую точку контроля доступа.
- **Хранение данных**: вся PII (город, интересы) лежит в локальном SQLite. Для продакшена вынесите в внешний Postgres и добавьте шифрование/бэкапы.

## Как протестировать без настоящего MAX

1. Запустите backend и bot по инструкциям выше.
2. Отправьте запрос, имитирующий webhook:
   ```powershell
   curl -X POST http://localhost:8010/bot/webhook `
        -H "Content-Type: application/json" `
        -H "X-MAX-BOT-TOKEN: f9LHodD0cOLarUT0Wy...." `
        -d '{
          "event": "message",
          "message": {
            "chat_id": "chat-1",
            "user_id": "vk-777",
            "text": "/start"
          }
        }'
   ```
3. Продолжайте слать сообщения (`{"text": "Москва"}`, и т.д.) — бот вернёт `messages` с подсказками.
4. После завершения онбординга вызовите `{"text": "пульс"}` и убедитесь, что ответ содержит список задач — это значит, что связка с backend работает.

## Полезные ссылки
- Подключение MAX Business (боты): https://dev.max.ru/docs/maxbusiness/connection#Этап%203.%20Создание%20чат-бота

## Запуск через Docker

В репозитории лежит `Dockerfile`, который собирает фронтенд (Vite) и упаковывает backend (FastAPI) вместе со статикой.

1. Соберите образ из корня проекта:
   ```bash
   docker build -t max-compassion .
   ```
2. Подготовьте `.env` с переменными как для backend, так и для бота (можно объединить `backend/.env` и `bot/.env` в новый `docker.env`; обязательно укажите `BOT_TOKEN`, `BACKEND_BASE_URL`, `BACKEND_TOKEN`, `STATE_DB_URL` и т.д.).
3. Запустите контейнер, пробросив порт 8000 (backend + miniapp). Внутри автоматически стартуют backend (Uvicon) и long polling бот (`python -m bot.app.poller`):
   ```bash
   docker run --rm -p 8000:8000 --env-file docker.env max-compassion
   ```
   Внутри поднимаются два процесса:
   - `uvicorn app.main:app --port 8000` из каталога `backend` — API и мини-приложение по `http://127.0.0.1:8000` (миниapp: `/miniapp/`);
   - `python -m bot.app.poller` — long polling, который слушает `GET /updates` и отправляет сообщения через `MAX API`.
4. Если дополнительно нужен webhook (например, для локальной отладки), запустите `uvicorn app.main:app --port 8010` из каталога `bot` на хосте либо соберите отдельный контейнер. В большинстве случаев long polling (который уже включён в образ) достаточно.
   ```bash
   cd bot
   python -m app.poller
   ```
   Если нужен отдельный контейнер, можно собрать лёгкий образ на основе Python (например, `python:3.11-slim`), скопировать туда каталог `bot`, установить `pip install -r requirements.txt` и стартовать `python -m app.poller` с тем же `.env` (в docker-compose и т.п.). Важно передать `BOT_TOKEN`, `BACKEND_BASE_URL=http://backend-container:8000/api/v1` и т.д.

## Деплой на сервер

1. Подключитесь к серверу:
   ```
   ssh root@212.67.11.8
   ```
2. Перейдите в корень репозитория и обновите код:
   ```
   cd /opt/max_bot/MAX_BOT
   git pull origin main
   ```
3. Настройте переменные окружения (`.env` в `backend/`, `bot/`). Для bэкенда и бота используйте реальные токены и URL API, для фронта `VITE_API_BASE=https://socbotmax.ru/api/v1`.
4. Установите зависимости и запустите backend с systemd:
   ```
   cd backend
   python -m pip install -r requirements.txt
  sudo systemctl restart maxbot-backend
   ```
5. Сборка мини-приложения:
   ```
   cd /opt/max_bot/MAX_BOT/application
   
   npm install
   
   npm run build
   
   sudo rm -rf /opt/max_bot/application/dist
   
   sudo mkdir -p /opt/max_bot/application/dist
   
   sudo cp -r dist/* /opt/max_bot/application/dist/
   
   sudo chown -R www-data:www-data /opt/max_bot/application/dist
   
   sudo chmod -R o+rX /opt/max_bot/application/dist
   
   sudo chmod o+x /opt /opt/max_bot /opt/max_bot/application
   ```
   Права `www-data` + `o+rX` позволяют nginx читать файлы; не забудьте открыть доступ и на каталоги (`chmod o+x`), иначе Nginx получит `Permission denied`.
6. Конфиг nginx для мини-приложения должен отдавать реальные файлы `assets`, иначе браузер получит HTML вместо JS. Пример:
   ```
   location /miniapp/assets/ {
       alias /opt/max_bot/application/dist/assets/;
       try_files $uri =404;
       access_log off;
   }

   location /miniapp/ {
       alias /opt/max_bot/application/dist/;
       try_files $uri $uri/ /miniapp/index.html;
   }
   ```
7. Перезапустите nginx и бота, чтобы применились новые статические файлы и webhook-логика:
   ```
   sudo nginx -t && sudo systemctl reload nginx
   sudo systemctl restart maxbot-bot
   ```
8. Проверьте работу:
   - `curl -I https://socbotmax.ru/miniapp/` должен вернуть `200 OK`.
   - `journalctl -u maxbot-bot -n 20 --no-pager` показывает обработку запросов.
   - Мини-приложение доступно по ссылке и отвечает на `/api/v1` запросы.

9. Если у вас белый экран при деплое, то вы не поменяли локальный хост на ваш URL.
На сервере перейдите по application/.env например через nano и замените внутри файла ссылку на сайт актуальный.
