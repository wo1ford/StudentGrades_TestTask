from typing import TypeVar, Generic

from app.database import Database

# Обобщённый тип для моделей
T = TypeVar('T')


class BaseRepository(Generic[T]):
    
    def __init__(self, db: Database) -> None:
        self._db = db