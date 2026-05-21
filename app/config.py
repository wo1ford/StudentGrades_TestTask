from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    
    # Параметры подключения к базе данных
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/grades_db"
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "grades_db"
    database_user: str = "user"
    database_password: str = "password"
    
    # Настройки приложения
    max_file_size: int = 10 * 1024 * 1024  # 10 МБ
    batch_size: int = 1000
    
    # Настройки пула соединений с БД
    db_pool_min_size: int = 5  # Мин кол-во соединений в пуле
    db_pool_max_size: int = 20  # Макс кол-во соединений в пуле
    
    class Config:
        """ Конфигурация загрузки настроек """
        env_file = ".env"  # Файл с переменными окружения
        env_file_encoding = "utf-8"  # Кодировка файла


@lru_cache()
def get_settings() -> Settings:
    """ Получение закэшированного экземпляра настроек """
    return Settings()