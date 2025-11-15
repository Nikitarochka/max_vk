# frontend build
FROM node:20 AS frontend-build
WORKDIR /app/application
COPY application/package.json application/package-lock.json* ./
RUN npm install
COPY application/ ./
RUN npm run build

# backend + bot image
FROM python:3.11-slim AS backend
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

# зависимости и код
COPY backend/requirements.txt ./backend-requirements.txt
COPY bot/requirements.txt ./bot-requirements.txt
RUN pip install --no-cache-dir -r backend-requirements.txt \
    && pip install --no-cache-dir -r bot-requirements.txt \
    && rm backend-requirements.txt bot-requirements.txt
COPY backend ./backend
COPY bot ./bot
COPY --from=frontend-build /app/application/dist ./backend/app/static

# стартовый скрипт
COPY docker-start.sh /app/start.sh
RUN chmod +x /app/start.sh

ENV PYTHONPATH=/app/backend:/app/bot \
    MAX_BOT_TOKEN=""
EXPOSE 8000
CMD ["/app/start.sh"]
