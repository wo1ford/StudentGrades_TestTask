from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.database import db
from app.repositories.grades import GradesRepository
from app.routers.grades import router as grades_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """ Управление жизненным циклом приложения """
    await db.connect()
    repo = GradesRepository(db)
    await repo.create_tables()
    yield
    await db.disconnect()


app = FastAPI(
    title="Grades Service",
    description="Сервис для управления и анализа оценок студентов",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Монтируем статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")

# Главная страница
@app.get("/")
async def root():
    """Отдаёт веб-интерфейс."""
    return FileResponse("static/index.html")

# Health check
@app.get("/health")
async def health_check() -> dict:
    return {"status": "healthy"}

# API роутеры
app.include_router(grades_router)
