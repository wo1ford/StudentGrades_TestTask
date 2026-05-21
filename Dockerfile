FROM python:3.11-slim
WORKDIR /app

# Установка сис зависимостей
# gcc
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*  # Очищаем кэш apt для уменьшения размера образа


COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Пользователь
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]