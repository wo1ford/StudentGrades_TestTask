from typing import List

from app.database import Database
from app.repositories.grades import GradesRepository
from app.models.schemas import StudentWithTwos


class AnalyticsService:
    
    def __init__(self, db: Database) -> None:
        """ Инициализация сервиса аналитики """
        self._repo = GradesRepository(db)
    
    async def get_students_more_than_three_twos(self) -> List[StudentWithTwos]:
        """ Список студентов с количеством двоек > 3 """
        records = await self._repo.get_students_with_twos_greater_than(3)
        
        # Из БД в Pydantic модели для ответа API
        return [
            StudentWithTwos(
                full_name=record['full_name'],
                count_twos=record['count_twos']
            )
            for record in records
        ]
    
    async def get_students_less_than_five_twos(self) -> List[StudentWithTwos]:
        """ Список студентов с количеством двоек < 5 """
        records = await self._repo.get_students_with_twos_less_than(5)
        
        return [
            StudentWithTwos(
                full_name=record['full_name'],
                count_twos=record['count_twos']
            )
            for record in records
        ]