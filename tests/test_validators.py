import pytest

from app.models.validators import CSVValidator
from app.models.schemas import GradeRecord


class TestCSVValidator:

    
    def test_validate_headers_correct(self) -> None:
        """ Тест: корректные заголовки проходят валидацию """
        headers = ['full_name', 'subject', 'grade', 'date']
        is_valid, error = CSVValidator.validate_headers(headers)
        assert is_valid  # Валидация должна пройти
        assert error == ""  # Без ошибок
    
    def test_validate_headers_missing(self) -> None:
        """ Тест: отсутствие обязательных колонок определяется """
        headers = ['full_name', 'subject']  # Нет grade и date
        is_valid, error = CSVValidator.validate_headers(headers)
        assert not is_valid  # Валидация должна провалиться
        assert "Отсутствуют обязательные колонки" in error  # Понятное сообщение
    
    def test_validate_headers_extra(self) -> None:
        """ Тест: дополнительные колонки не мешают валидации """
        headers = ['full_name', 'subject', 'grade', 'date', 'extra_column']
        is_valid, error = CSVValidator.validate_headers(headers)
        assert is_valid  # Дополнительные колонки разрешены
        assert error == ""
    
    def test_validate_headers_case_insensitive(self) -> None:
        """ Тест: валидация не чувствительна к регистру заголовков """
        headers = ['FULL_NAME', 'Subject', 'Grade', 'DATE']
        is_valid, error = CSVValidator.validate_headers(headers)
        assert is_valid  # Разный регистр должен работать
    
    def test_validate_headers_with_whitespace(self) -> None:
        """ Тест: пробелы вокруг заголовков не мешают """
        headers = [' full_name ', ' subject', 'grade ', ' date ']
        is_valid, error = CSVValidator.validate_headers(headers)
        assert is_valid  # Пробелы должны обрезаться
    
    def test_validate_record_correct(self) -> None:
        """ Тест: корректная запись успешно валидируется """
        record = {
            'full_name': 'Иванов Иван Иванович',
            'subject': 'Математика',
            'grade': '5',  # Строка, должна преобразоваться в число
            'date': '2024-01-15'
        }
        is_valid, error, grade_record = CSVValidator.validate_record(record)
        assert is_valid
        assert isinstance(grade_record, GradeRecord)  # Должна вернуться модель
        assert grade_record.grade == 5  # Оценка преобразовалась в int
    
    def test_validate_record_invalid_grade(self) -> None:
        """ Тест: оценка вне диапазона 1-5 отклоняется """
        record = {
            'full_name': 'Иванов Иван',
            'subject': 'Математика',
            'grade': '6',  # Больше максимальной
            'date': '2024-01-15'
        }
        is_valid, error, grade_record = CSVValidator.validate_record(record)
        assert not is_valid
        assert grade_record is None  # Не должно создавать модель при ошибке
    
    def test_validate_record_invalid_date(self) -> None:
        """ Тест: некорректная дата отклоняется """
        record = {
            'full_name': 'Иванов Иван',
            'subject': 'Математика',
            'grade': '5',
            'date': '2024-13-45'  # Несуществующий месяц и день
        }
        is_valid, error, grade_record = CSVValidator.validate_record(record)
        assert not is_valid
    
    def test_validate_record_empty_name(self) -> None:
        """ Тест: пустое ФИО отклоняется """
        record = {
            'full_name': '',  # Пустая строка
            'subject': 'Математика',
            'grade': '5',
            'date': '2024-01-15'
        }
        is_valid, error, grade_record = CSVValidator.validate_record(record)
        assert not is_valid  # Пустое имя недопустимо
    
    def test_validate_record_grade_boundaries(self) -> None:
        """ Тест: проверка граничных значений оценок """
        # Проверяем допустимые
        for grade in [1, 2, 3, 4, 5]:
            record = {
                'full_name': 'Иванов Иван',
                'subject': 'Математика',
                'grade': str(grade),
                'date': '2024-01-15'
            }
            is_valid, error, _ = CSVValidator.validate_record(record)
            assert is_valid, f"Оценка {grade} должна быть допустимой"
        
        # Проверяем НЕдопустимые
        for grade in [0, 6, -1, 100]:
            record = {
                'full_name': 'Иванов Иван',
                'subject': 'Математика',
                'grade': str(grade),
                'date': '2024-01-15'
            }
            is_valid, error, _ = CSVValidator.validate_record(record)
            assert not is_valid, f"Оценка {grade} должна быть отклонена"
    
    def test_validate_record_name_normalization(self) -> None:
        """Тест: нормализация ФИО """
        record = {
            'full_name': '  Иванов   Иван  Иванович  ',
            'subject': 'Математика',
            'grade': '5',
            'date': '2024-01-15'
        }
        is_valid, error, grade_record = CSVValidator.validate_record(record)
        assert is_valid
        assert grade_record.full_name == "Иванов Иван Иванович"