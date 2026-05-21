from typing import List, Tuple, Set, Optional

from app.models.schemas import GradeRecord


class CSVValidator:
    """ Валидатор CSV файлов с оценками """
    
    HEADER_MAPPINGS = {
        'full_name': {'full_name', 'фио', 'fio', 'студент', 'student'},
        'subject': {'subject', 'предмет', 'дисциплина', 'discipline'},
        'grade': {'grade', 'оценка', 'mark', 'балл'},
        'date': {'date', 'дата', 'day'},
    }
    
    @classmethod
    def _normalize_header(cls, header: str) -> str:
        return header.strip().lower()
    
    @classmethod
    def _match_header(cls, header: str) -> Optional[str]:
        normalized = cls._normalize_header(header)
        for standard_name, aliases in cls.HEADER_MAPPINGS.items():
            if normalized in aliases:
                return standard_name
        return None
    
    @classmethod
    def validate_headers(cls, headers: List[str]) -> Tuple[bool, str, dict]:
        mapping = {}
        found_standards = set()
        
        for header in headers:
            standard = cls._match_header(header)
            if standard:
                mapping[cls._normalize_header(header)] = standard
                found_standards.add(standard)
        
        missing = {'full_name', 'grade', 'date'} - found_standards
        
        if missing:
            return False, f"Не найдены колонки: {', '.join(missing)}", {}
        
        return True, "", mapping
    
    @classmethod
    def validate_record(cls, record: dict, header_mapping: dict = None) -> Tuple[bool, str, Optional[GradeRecord]]:
        try:
            if header_mapping:
                mapped_record = {}
                for key, value in record.items():
                    standard_key = header_mapping.get(key, key)
                    mapped_record[standard_key] = value
                record = mapped_record
            
            cleaned_record = {
                'full_name': ' '.join(str(record.get('full_name', '')).split()),
                'subject': str(record.get('subject', '')).strip() or 'Общий предмет',
                'grade': record.get('grade'),
                'date': str(record.get('date', '')).strip(),
            }
            
            grade = GradeRecord(**cleaned_record)
            return True, "", grade
            
        except ValueError as e:
            return False, f"Ошибка валидации: {str(e)}", None
        except Exception as e:
            return False, f"Неожиданная ошибка: {str(e)}", None
