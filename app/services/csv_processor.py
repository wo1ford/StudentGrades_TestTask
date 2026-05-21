from typing import Tuple, List
from io import StringIO
import csv
from datetime import datetime, date

from app.database import Database
from app.repositories.grades import GradesRepository
from app.models.validators import CSVValidator


class CSVProcessor:
    """Обработчик CSV файлов с оценками."""
    
    def __init__(self, db: Database, batch_size: int = 1000) -> None:
        self._repo = GradesRepository(db)
        self._batch_size = batch_size
        self._validator = CSVValidator()
    
    def _detect_delimiter(self, content: str) -> str:
        first_line = content.split('\n')[0]
        if ';' in first_line and first_line.count(';') >= 2:
            return ';'
        return ','
    
    def _parse_date(self, date_str: str) -> date:
        """
        Конвертирует дату из разных форматов в объект date.
        """
        formats = ['%d.%m.%Y', '%Y-%m-%d']
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
        raise ValueError(f"Не удалось распознать дату: {date_str}")
    
    async def process_file(
        self, 
        file_content: bytes, 
        filename: str
    ) -> Tuple[int, int, List[str]]:
        
        try:
            content = file_content.decode('utf-8-sig')
        except UnicodeDecodeError:
            try:
                content = file_content.decode('cp1251')
            except UnicodeDecodeError:
                content = file_content.decode('latin-1')
        
        delimiter = self._detect_delimiter(content)
        
        csv_file = StringIO(content)
        reader = csv.reader(csv_file, delimiter=delimiter)
        
        try:
            headers = next(reader)
        except StopIteration:
            raise ValueError("CSV файл пуст")
        
        headers = [h.strip() for h in headers]
        
        is_valid, error_msg, header_mapping = self._validator.validate_headers(headers)
        if not is_valid:
            raise ValueError(f"Некорректные заголовки: {error_msg}")
        
        batch: List[Tuple[int, str, int, date]] = []
        errors: List[str] = []
        processed_count = 0
        student_cache: dict = {}
        
        for row_num, row in enumerate(reader, start=2):
            if not row or all(c.strip() == '' for c in row):
                continue
            
            record = {}
            for i, value in enumerate(row):
                if i < len(headers):
                    key = self._validator._normalize_header(headers[i])
                    record[key] = value.strip()
            
            filtered_record = {}
            for key, value in record.items():
                standard = header_mapping.get(key)
                if standard:
                    filtered_record[standard] = value
            
            if not filtered_record:
                continue
            
            # Конвертируем дату в объект date
            parsed_date = None
            if 'date' in filtered_record:
                try:
                    parsed_date = self._parse_date(filtered_record['date'])
                    filtered_record['date'] = parsed_date.strftime('%Y-%m-%d')
                except ValueError as e:
                    errors.append(f"Строка {row_num}: {str(e)}")
                    continue
            
            is_valid, error_msg, grade_record = self._validator.validate_record(filtered_record)
            
            if not is_valid:
                errors.append(f"Строка {row_num}: {error_msg}")
                continue
            
            student_id = student_cache.get(grade_record.full_name)
            if not student_id:
                student_id = await self._repo.upsert_student(grade_record.full_name)
                student_cache[grade_record.full_name] = student_id
            
            
            batch.append((
                student_id,
                grade_record.subject,
                grade_record.grade,
                parsed_date 
            ))
            processed_count += 1
            
            if len(batch) >= self._batch_size:
                await self._repo.batch_insert_grades(batch)
                batch = []
        
        if batch:
            await self._repo.batch_insert_grades(batch)
        
        unique_students = await self._repo.get_unique_student_count()
        
        return processed_count, unique_students, errors
