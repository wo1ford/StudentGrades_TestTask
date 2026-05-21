import pytest
import pytest_asyncio

from app.services.csv_processor import CSVProcessor
from app.repositories.grades import GradesRepository


class TestCSVProcessor:


    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_db) -> None:
        self.processor = CSVProcessor(test_db, batch_size=100)
        self.repo = GradesRepository(test_db)
    
    @pytest.mark.asyncio
    async def test_process_valid_file(self, sample_csv_content: bytes) -> None:
        """ Тест: успешная обработка валидного CSV файла """
        records, students, errors = await self.processor.process_file(
            sample_csv_content, 
            'test.csv'
        )
        
        assert records > 0, "Должны быть загруженные записи"
        assert students > 0, "Должны быть уникальные студенты"
        assert len(errors) == 0, "Не должно быть ошибок"
    
    @pytest.mark.asyncio
    async def test_process_empty_file(self) -> None:
        """Тест: пустой файл вызывает исключение."""
        with pytest.raises(ValueError, match="CSV файл пуст"):
            await self.processor.process_file(b'', 'empty.csv')
    
    @pytest.mark.asyncio
    async def test_process_file_with_errors(self, sample_csv_content: bytes) -> None:
        """ Тест: файл с частично некорректными данными """
        # Добавляем строку с ошибкой
        content = sample_csv_content + b'\n,Математика,6,2024-01-15\n'
        
        records, students, errors = await self.processor.process_file(
            content, 
            'test.csv'
        )
        
        assert len(errors) > 0, "Должны быть ошибки валидации"
        assert records > 0, "Корректные записи должны быть загружены"
    
    @pytest.mark.asyncio
    async def test_process_file_duplicate_students(self, sample_csv_content: bytes) -> None:
        """ Тест: обработка дублирующихся студентов """
        # Первая загрузка
        records1, students1, errors1 = await self.processor.process_file(
            sample_csv_content, 
            'test.csv'
        )
        
        # Вторая загрузка того же файла
        records2, students2, errors2 = await self.processor.process_file(
            sample_csv_content, 
            'test.csv'
        )
        
        # Студентов не должно стать больше
        assert students2 == students1, "Количество студентов не должно измениться"
        # А записей добавилось
        assert records2 == records1, "Количество записей должно быть одинаковым"
    
    @pytest.mark.asyncio
    async def test_batch_processing(self) -> None:
        """ Тест: обработка большого количества записей """
        # Создаём файлик с 500 записями 
        csv_data = "full_name,subject,grade,date\n"
        for i in range(500):
            csv_data += f"Студент {i},Предмет,5,2024-01-15\n"
        
        content = csv_data.encode('utf-8')
        records, students, errors = await self.processor.process_file(
            content, 
            'large.csv'
        )
        
        assert records == 500, f"Должны быть загружены все 500 записей, а не {records}"
        assert students == 500, f"Должно быть 500 уникальных студентов"
        assert len(errors) == 0, "Не должно быть ошибок"
    
    @pytest.mark.asyncio
    async def test_encoding_cp1251(self) -> None:
        """ Тест: обработка файла в кодировке CP1251 (кириллица Windows) """

        csv_data = "full_name,subject,grade,date\n"
        csv_data += "Иванов Иван,Математика,5,2024-01-15\n"
        
        content = csv_data.encode('cp1251')
        
        records, students, errors = await self.processor.process_file(
            content, 
            'test.csv'
        )
        
        assert records == 1
        assert students == 1
        assert len(errors) == 0