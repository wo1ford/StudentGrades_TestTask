# Grades Service

REST API сервис для пакетной загрузки и анализа успеваемости студентов

## Стек

| Слой | Технология |
|---|---|
| API | FastAPI 0.104, Uvicorn 0.24 |
| База данных | PostgreSQL 15, asyncpg 0.29 (connection pool) |
| Валидация | Pydantic 2.5, кастомные валидаторы CSV |
| Тестирование | pytest 7.4, pytest-asyncio, httpx |
| Веб-интерфейс | Vanilla JS, CSS Custom Properties |

## Скриншоты

### Главная страница — загрузка CSV
![Главная страница](screenshots/main.png)

### Вывод результатов анализа
![Результаты](screenshots/results.png)

## Что реализовано

### Загрузка данных
- Приём CSV через `multipart/form-data`
- Автоопределение разделителя (`,` или `;`)
- Автоматический маппинг заголовков: русские (`ФИО`, `Оценка`, `Дата`) и английские (`full_name`, `grade`, `date`)
- Игнорирование лишних колонок (например, `Номер группы`)
- Поддержка форматов дат: `DD.MM.YYYY` и `YYYY-MM-DD`
- Пакетная вставка в БД — 1000 записей за транзакцию
- Дедупликация студентов через `INSERT ... ON CONFLICT`

### Валидация
- Проверка обязательных полей: ФИО, оценка, дата
- Границы оценки: [1, 5]
- Нормализация ФИО: удаление лишних пробелов
- Валидация формата даты
- Частичные ошибки не прерывают обработку — ошибочные строки пропускаются, валидные сохраняются

### Аналитические endpoint'ы
- `GET /students/more-than-3-twos` — студенты с >3 двоек, сортировка по убыванию
- `GET /students/less-than-5-twos` — студенты с <5 двоек, сортировка по убыванию
- Запросы на чистом SQL через `asyncpg`, без ORM
- Используются B-tree индексы: `idx_grades_grade`, `idx_grades_student_id`

### Веб-интерфейс
- Drag & Drop загрузка CSV
- Отображение статистики после загрузки
- Вкладки для переключения между аналитическими срезами
- Индикация уровня проблем (зелёный/жёлтый/красный)
- Статус загрузки и сообщения об ошибках

### Производительность
- Connection pooling: 5-20 соединений
- Пакетная вставка: `executemany` в транзакции
- Кэширование ID студентов в памяти при загрузке
- Асинхронная обработка на всём стеке (FastAPI + asyncpg)

## Установка и запуск

### Требования
- Python 3.11 или 3.12
- PostgreSQL 15
- pip

### 1. Клонирование

```bash
git clone https://github.com/user/grades-service.git
cd grades-service
```

### 2. Установка и запуск

```bash
# Виртуальное окружение
python3 -m venv venv
source venv/bin/activate

# Зависимости
pip install -r requirements.txt

# PostgreSQL (macOS)
brew install postgresql@15
brew services start postgresql@15

psql postgres << SQL
CREATE USER db_user WITH PASSWORD 'db_password';
CREATE DATABASE grades_db OWNER db_user;
GRANT ALL PRIVILEGES ON DATABASE grades_db TO db_user;
SQL

# Запуск сервера
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Web Интерфейс
Открыть: http://localhost:8000
