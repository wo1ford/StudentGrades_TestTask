from typing import List, Tuple, Optional

import asyncpg

from app.database import Database
from app.repositories.base import BaseRepository


class GradesRepository(BaseRepository):

    
    async def create_tables(self) -> None:

        query = """
        CREATE TABLE IF NOT EXISTS students (
            id SERIAL PRIMARY KEY,
            full_name VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(full_name)  -- Гарантируем уникальность ФИО
        );
        
        CREATE TABLE IF NOT EXISTS grades (
            id SERIAL PRIMARY KEY,
            student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
            subject VARCHAR(100) NOT NULL,
            grade INTEGER NOT NULL CHECK (grade >= 1 AND grade <= 5),
            date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_grades_student_id ON grades(student_id);
        CREATE INDEX IF NOT EXISTS idx_grades_grade ON grades(grade);
        CREATE INDEX IF NOT EXISTS idx_students_full_name ON students(full_name);
        """
        await self._db.execute(query)
    
    async def upsert_student(self, full_name: str) -> int:

        query = """
        INSERT INTO students (full_name)
        VALUES ($1)
        ON CONFLICT (full_name) DO UPDATE SET full_name = EXCLUDED.full_name
        RETURNING id
        """
        return await self._db.fetchval(query, full_name)
    
    async def batch_insert_grades(self, records: List[Tuple[int, str, int, str]]) -> int:

        query = """
        INSERT INTO grades (student_id, subject, grade, date)
        VALUES ($1, $2, $3, $4)
        """
        
        # Транзакция
        async with self._db._pool.acquire() as conn:
            async with conn.transaction():
                # executemany - выполняет запрос для каждого набора параметров
                await conn.executemany(query, records)
        
        return len(records)
    
    async def get_students_with_twos_greater_than(self, threshold: int) -> List[asyncpg.Record]:
        query = """
        SELECT 
            s.full_name,
            COUNT(*) as count_twos
        FROM students s
        INNER JOIN grades g ON s.id = g.student_id
        WHERE g.grade = 2  -- Использует индекс idx_grades_grade
        GROUP BY s.id, s.full_name
        HAVING COUNT(*) > $1  -- Фильтрация после агрегации
        ORDER BY count_twos DESC  -- Самые проблемные студенты сверху
        """
        return await self._db.fetch(query, threshold)
    
    async def get_students_with_twos_less_than(self, threshold: int) -> List[asyncpg.Record]:
        
        query = """
        SELECT 
            s.full_name,
            COUNT(*) as count_twos
        FROM students s
        INNER JOIN grades g ON s.id = g.student_id
        WHERE g.grade = 2
        GROUP BY s.id, s.full_name
        HAVING COUNT(*) < $1
        ORDER BY count_twos DESC
        """
        return await self._db.fetch(query, threshold)
    
    async def get_unique_student_count(self) -> int:

        query = "SELECT COUNT(*) FROM students"
        return await self._db.fetchval(query)
    
    async def get_total_grades_count(self) -> int:

        query = "SELECT COUNT(*) FROM grades"
        return await self._db.fetchval(query)