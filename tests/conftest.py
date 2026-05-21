import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI

from app.main import app
from app.database import db, Database
from app.repositories.grades import GradesRepository


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """ Создание event loop для асинхронных тестов """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_db() -> AsyncGenerator[Database, None]:
    """ Создание тестовой базы данных """
    
    # Переопределяем URL на тестовую базу
    db._settings.database_url = "postgresql://test_user:test_password@localhost:5433/test_grades_db"
    
    # Подключаемся к тестовой БД
    await db.connect()
    
    # Создаём таблицы для тестов
    repo = GradesRepository(db)
    await repo.create_tables()
    
    yield db
    
    # Очищаем тестовую БД 
    await db.execute("DROP TABLE IF EXISTS grades CASCADE")
    await db.execute("DROP TABLE IF EXISTS students CASCADE")
    await db.disconnect()


@pytest_asyncio.fixture(scope="function")
async def client(test_db: Database) -> AsyncGenerator[AsyncClient, None]:
    """ Создание тестового HTTP клиента """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_csv_content() -> bytes:
    """ Генерация тестового CSV с небольшим набором данных """
    csv_data = "full_name,subject,grade,date\n"
    csv_data += "Иванов Иван Иванович,Математика,5,2024-01-15\n"
    csv_data += "Иванов Иван Иванович,Физика,2,2024-01-16\n"
    csv_data += "Петров Петр Петрович,Математика,4,2024-01-15\n"
    csv_data += "Сидоров Сидор Сидорович,Математика,2,2024-01-17\n"
    return csv_data.encode('utf-8')


@pytest.fixture
def sample_csv_with_many_twos() -> bytes:
    """ Генерация CSV со студентами, имеющими разное количество двоек """
    csv_data = "full_name,subject,grade,date\n"
    
    # Студент с 5 двойками
    for i in range(5):
        csv_data += f"Иванов Иван,Предмет{i},2,2024-01-{15+i}\n"
    
    # Студент с 2 двойками
    for i in range(2):
        csv_data += f"Петров Петр,Предмет{i},2,2024-02-{1+i}\n"
    
    # Студент с 4 двойками
    for i in range(4):
        csv_data += f"Сидоров Сидор,Предмет{i},2,2024-03-{1+i}\n"
    
    return csv_data.encode('utf-8')