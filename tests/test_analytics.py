import pytest
import pytest_asyncio
from typing import List

from app.services.analytics import AnalyticsService
from app.repositories.grades import GradesRepository
from app.models.schemas import StudentWithTwos


class TestAnalyticsService:
    
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_db) -> None:
        self.service = AnalyticsService(test_db)
        self.repo = GradesRepository(test_db)
    
    @pytest.mark.asyncio
    async def test_more_than_three_twos_empty_db(self) -> None:
        """ Тест: запрос к пустой базе данных """
        result = await self.service.get_students_more_than_three_twos()
        
        assert isinstance(result, list), "Должен вернуться список"
        assert len(result) == 0, "Список должен быть пустым"
    
    @pytest.mark.asyncio
    async def test_less_than_five_twos_empty_db(self) -> None:
        """ Тест: запрос студентов с <5 двойками к пустой БД """
        result = await self.service.get_students_less_than_five_twos()
        
        assert isinstance(result, list)
        assert len(result) == 0
    
    @pytest.mark.asyncio
    async def test_more_than_three_twos_boundary(self) -> None:
        """ Тест: проверка пограничного случая """
        # Создаём студента с ровно 3 двойками
        student_id = await self.repo.upsert_student("Петров Петр Петрович")
        grades = [
            (student_id, "Математика", 2, "2024-01-15"),
            (student_id, "Физика", 2, "2024-01-16"),
            (student_id, "Химия", 2, "2024-01-17"),
        ]
        await self.repo.batch_insert_grades(grades)
        
        # Запрашиваем студентов с >3 двойками
        result = await self.service.get_students_more_than_three_twos()
        
        # Студент с 3 двойками не должен попасть (3 не больше 3)
        assert len(result) == 0, f"Студент с 3 двойками не должен попасть в >3"
    
    @pytest.mark.asyncio
    async def test_more_than_three_twos_with_data(self) -> None:
        """ Тест: корректное определение студентов с >3 двойками """
        # Создаём студентов с разным количеством двоек
        ivanov_id = await self.repo.upsert_student("Иванов Иван Иванович")
        petrov_id = await self.repo.upsert_student("Петров Петр Петрович")
        sidorov_id = await self.repo.upsert_student("Сидоров Сидор Сидорович")
        
        # Иванов: 5 двоек
        for i in range(5):
            await self.repo.batch_insert_grades([
                (ivanov_id, f"Предмет{i}", 2, f"2024-01-{15+i}")
            ])
        
        # Петров: 3 двойки
        for i in range(3):
            await self.repo.batch_insert_grades([
                (petrov_id, f"Предмет{i}", 2, f"2024-02-{1+i}")
            ])
        
        # Сидоров: 1 двойка
        await self.repo.batch_insert_grades([
            (sidorov_id, "Математика", 2, "2024-03-01")
        ])
        
        result = await self.service.get_students_more_than_three_twos()
        
        # Только Иванов в итоговом 
        assert len(result) == 1, f"Ожидался 1 студент, получили {len(result)}"
        assert result[0].full_name == "Иванов Иван Иванович"
        assert result[0].count_twos == 5
    
    @pytest.mark.asyncio
    async def test_less_than_five_twos_boundary(self) -> None:
        """ Тест: проверка пограничного случая - ровно 5 двоек """
        student_id = await self.repo.upsert_student("Иванов Иван Иванович")
        grades = [
            (student_id, f"Предмет{i}", 2, f"2024-01-{15+i}")
            for i in range(5)
        ]
        await self.repo.batch_insert_grades(grades)
        
        result = await self.service.get_students_less_than_five_twos()
        
        # Студент с 5 двойками не должен попасть (5 не меньше 5)
        assert len(result) == 0, f"Студент с 5 двойками не должен попасть в <5"
    
    @pytest.mark.asyncio
    async def test_less_than_five_twos_with_data(self) -> None:
        """ Тест: корректное определение студентов с <5 двойками """
        ivanov_id = await self.repo.upsert_student("Иванов Иван Иванович")
        petrov_id = await self.repo.upsert_student("Петров Петр Петрович")
        sidorov_id = await self.repo.upsert_student("Сидоров Сидор Сидорович")
        
        # Иванов: 5 двоек
        for i in range(5):
            await self.repo.batch_insert_grades([
                (ivanov_id, f"Предмет{i}", 2, f"2024-01-{15+i}")
            ])
        
        # Петров: 3 двойки
        for i in range(3):
            await self.repo.batch_insert_grades([
                (petrov_id, f"Предмет{i}", 2, f"2024-02-{1+i}")
            ])
        
        # Сидоров: 1 двойка
        await self.repo.batch_insert_grades([
            (sidorov_id, "Математика", 2, "2024-03-01")
        ])
        
        result = await self.service.get_students_less_than_five_twos()
        
        # Петров и Сидоров должны попасть
        assert len(result) == 2, f"Ожидалось 2 студента, получили {len(result)}"
        
        # Проверяем, что оба студента есть в результате
        names = {student.full_name for student in result}
        assert "Петров Петр Петрович" in names
        assert "Сидоров Сидор Сидорович" in names
        
        # Иванова быть не должно
        assert "Иванов Иван Иванович" not in names
        
        # Проверяем корректность количества двоек
        for student in result:
            if student.full_name == "Петров Петр Петрович":
                assert student.count_twos == 3
            elif student.full_name == "Сидоров Сидор Сидорович":
                assert student.count_twos == 1
    
    @pytest.mark.asyncio
    async def test_student_with_only_fives(self) -> None:
        """ Тест: студент без двоек не попадает в результаты """
        # Создаём отличника
        student_id = await self.repo.upsert_student("Отличников Олег Олегович")
        
        # Все оценки - 5
        for i in range(10):
            await self.repo.batch_insert_grades([
                (student_id, f"Предмет{i}", 5, f"2024-01-{15+i}")
            ])
        
        # Проверяем оба запроса
        result_more = await self.service.get_students_more_than_three_twos()
        result_less = await self.service.get_students_less_than_five_twos()
        
        # Отличник не должен попасть ни в один список
        assert len(result_more) == 0, "Отличник не должен быть в списке >3 двоек"
        assert len(result_less) == 0, "Отличник не должен быть в списке <5 двоек"
    
    @pytest.mark.asyncio
    async def test_mixed_grades(self) -> None:
        """ Тест: студент с разными оценками """
        student_id = await self.repo.upsert_student("Смешанный Студент")
        
        # Добавляем разные оценки
        grades_data = [
            (student_id, "Математика", 5, "2024-01-15"),
            (student_id, "Физика", 2, "2024-01-16"),
            (student_id, "Химия", 2, "2024-01-17"),
            (student_id, "Биология", 4, "2024-01-18"),
            (student_id, "История", 2, "2024-01-19"),
            (student_id, "География", 5, "2024-01-20"),
            (student_id, "Литература", 2, "2024-01-21"),
        ]
        
        await self.repo.batch_insert_grades(grades_data)
        
        # Запрашиваем >3 двоек (у студента их 4)
        result_more = await self.service.get_students_more_than_three_twos()
        
        assert len(result_more) == 1, "Студент с 4 двойками должен попасть в >3"
        assert result_more[0].full_name == "Смешанный Студент"
        assert result_more[0].count_twos == 4, "Должно быть посчитано только 4 двойки"
        
        # Для <5 двоек он тоже должен попасть (4 < 5)
        result_less = await self.service.get_students_less_than_five_twos()
        
        assert len(result_less) == 1
        assert result_less[0].full_name == "Смешанный Студент"
        assert result_less[0].count_twos == 4
    
    @pytest.mark.asyncio
    async def test_multiple_students_more_than_three(self) -> None:
        """ Тест: несколько студентов с >3 двойками """
        # Создаём несколько студентов с разным количеством двоек >3
        students_data = {
            "Иванов Иван": 5,
            "Петров Петр": 4,
            "Сидоров Сидор": 6,
            "Кузнецов Николай": 4,
        }
        
        for name, twos_count in students_data.items():
            student_id = await self.repo.upsert_student(name)
            grades = [
                (student_id, f"Предмет{i}", 2, f"2024-01-{15+i}")
                for i in range(twos_count)
            ]
            await self.repo.batch_insert_grades(grades)
        
        result = await self.service.get_students_more_than_three_twos()
        
        # Все студенты должны попасть (у всех >3 двоек)
        assert len(result) == 4, f"Ожидалось 4 студента, получили {len(result)}"
        
        # Проверяем сортировку по убыванию
        for i in range(len(result) - 1):
            assert result[i].count_twos >= result[i + 1].count_twos, \
                f"Результаты должны быть отсортированы по убыванию количества двоек"
        
        # Проверяем что первый студент имеет максимум двоек
        assert result[0].count_twos == 6, "Первый должен быть с наибольшим количеством двоек"
        assert result[0].full_name == "Сидоров Сидор"
    
    @pytest.mark.asyncio
    async def test_return_type(self) -> None:
        """ Тест: проверка типа возвращаемых данных """
        # Создаём тестовые данные
        student_id = await self.repo.upsert_student("Тестов Студент")
        await self.repo.batch_insert_grades([
            (student_id, "Математика", 2, "2024-01-15"),
            (student_id, "Физика", 2, "2024-01-16"),
        ])
        
        # Проверяем тип результата для <5
        result_less = await self.service.get_students_less_than_five_twos()
        
        assert len(result_less) > 0, "Должен быть хотя бы один результат"
        assert isinstance(result_less[0], StudentWithTwos), \
            "Результат должен быть экземпляром StudentWithTwos"
        assert hasattr(result_less[0], 'full_name'), "Должно быть поле full_name"
        assert hasattr(result_less[0], 'count_twos'), "Должно быть поле count_twos"
    
    @pytest.mark.asyncio
    async def test_student_with_exactly_four_twos(self) -> None:
        """ Тест: студент с ровно 4 двойками """
        student_id = await self.repo.upsert_student("Четыре-Два Студент")
        grades = [
            (student_id, f"Предмет{i}", 2, f"2024-01-{15+i}")
            for i in range(4)
        ]
        await self.repo.batch_insert_grades(grades)
        
        result_more = await self.service.get_students_more_than_three_twos()
        result_less = await self.service.get_students_less_than_five_twos()
        
        # Должен быть в обоих списках
        assert len(result_more) == 1, "Студент с 4 двойками должен быть в >3"
        assert len(result_less) == 1, "Студент с 4 двойками должен быть в <5"
        
        assert result_more[0].count_twos == 4
        assert result_less[0].count_twos == 4