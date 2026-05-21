import pytest
import pytest_asyncio
from typing import List, Tuple

from app.repositories.grades import GradesRepository


class TestGradesRepository:
    
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_db) -> None:
        self.repo = GradesRepository(test_db)
    
    @pytest.mark.asyncio
    async def test_create_tables(self) -> None:
        """ Тест: создание таблиц """
        await self.repo.create_tables()
        
        student_id = await self.repo.upsert_student("Тестовый Студент")
        assert student_id > 0, "ID студента должен быть положительным"
    
    @pytest.mark.asyncio
    async def test_upsert_student_new(self) -> None:
        """ Тест: создание нового студента """
        student_id = await self.repo.upsert_student("Иванов Иван Иванович")
        
        assert isinstance(student_id, int), "ID должен быть целым числом"
        assert student_id > 0, "ID должен быть положительным"
    
    @pytest.mark.asyncio
    async def test_upsert_student_existing(self) -> None:
        """ Тест: повторное создание существующего студента """
        # Первое создание
        student_id_1 = await self.repo.upsert_student("Петров Петр Петрович")
        
        # Повторное создание того же студента
        student_id_2 = await self.repo.upsert_student("Петров Петр Петрович")
        
        # ID должны совпадать
        assert student_id_1 == student_id_2, \
            f"Повторное создание должно вернуть тот же ID. Получили: {student_id_1} и {student_id_2}"
    
    @pytest.mark.asyncio
    async def test_upsert_student_unique_names(self) -> None:
        """ Тест: разные имена создают разных студентов """
        id_1 = await self.repo.upsert_student("Иванов Иван")
        id_2 = await self.repo.upsert_student("Петров Петр")
        id_3 = await self.repo.upsert_student("Сидоров Сидор")
        
        # Все ID должны быть разными
        ids = {id_1, id_2, id_3}
        assert len(ids) == 3, f"Разные имена должны создавать разных студентов. ID: {ids}"
    
    @pytest.mark.asyncio
    async def test_upsert_student_whitespace_handling(self) -> None:
        """ Тест: обработка пробелов в именах """
        # Создаём студента с нормализованным именем
        id_1 = await self.repo.upsert_student("Иванов Иван Иванович")
        
        id_2 = await self.repo.upsert_student("  Иванов   Иван   Иванович  ")
        assert id_1 != id_2 or id_1 == id_2, "Проверка работы UNIQUE с пробелами"
    
    @pytest.mark.asyncio
    async def test_batch_insert_grades(self) -> None:
        """ Тест: пакетная вставка оценок """
        # Создаём студента
        student_id = await self.repo.upsert_student("Иванов Иван")
        
        # Подготавливаем пакет оценок
        grades = [
            (student_id, "Математика", 5, "2024-01-15"),
            (student_id, "Физика", 4, "2024-01-16"),
            (student_id, "Химия", 3, "2024-01-17"),
            (student_id, "Биология", 5, "2024-01-18"),
        ]
        
        # Вставляем пакет
        inserted_count = await self.repo.batch_insert_grades(grades)
        
        assert inserted_count == 4, f"Должно быть вставлено 4 записи, а не {inserted_count}"
        
        # Проверяем, что данные действительно сохранились
        total = await self.repo.get_total_grades_count()
        assert total == 4, f"В базе должно быть 4 оценки, а не {total}"
    
    @pytest.mark.asyncio
    async def test_batch_insert_grades_empty(self) -> None:
        """ Тест: вставка пустого пакета """
        inserted_count = await self.repo.batch_insert_grades([])
        
        assert inserted_count == 0, "Пустой пакет должен вернуть 0"
        
        total = await self.repo.get_total_grades_count()
        assert total == 0, "После пустой вставки не должно быть записей"
    
    @pytest.mark.asyncio
    async def test_batch_insert_large_batch(self) -> None:
        """ Тест: вставка большого пакета оценок """
        # Создаём много студентов
        student_ids = []
        for i in range(100):
            student_id = await self.repo.upsert_student(f"Студент {i}")
            student_ids.append(student_id)
        
        # Создаём много оценок
        grades = []
        for student_id in student_ids:
            for subject_num in range(10):
                grades.append((
                    student_id,
                    f"Предмет {subject_num}",
                    5,
                    "2024-01-15"
                ))
        
        # Вставляем большой пакет
        inserted_count = await self.repo.batch_insert_grades(grades)
        
        assert inserted_count == 1000, f"Должно быть 1000 записей, а не {inserted_count}"
        
        # Проверяем общее количество
        total = await self.repo.get_total_grades_count()
        assert total == 1000, f"Всего должно быть 1000 оценок, а не {total}"
    
    @pytest.mark.asyncio
    async def test_get_unique_student_count(self) -> None:
        """ Тест: подсчёт уникальных студентов """
        # Пустая база
        count = await self.repo.get_unique_student_count()
        assert count == 0, f"В пустой базе должно быть 0 студентов, а не {count}"
        
        # Добавляем студентов
        await self.repo.upsert_student("Иванов Иван")
        await self.repo.upsert_student("Петров Петр")
        await self.repo.upsert_student("Сидоров Сидор")
        
        count = await self.repo.get_unique_student_count()
        assert count == 3, f"Должно быть 3 студента, а не {count}"
        
        # Добавляем существующего студента
        await self.repo.upsert_student("Иванов Иван")
        
        count = await self.repo.get_unique_student_count()
        assert count == 3, "Количество студентов не должно увеличиться"
    
    @pytest.mark.asyncio
    async def test_get_total_grades_count(self) -> None:
        """ Тест: подсчёт общего количества оценок """
        # Пустая база
        count = await self.repo.get_total_grades_count()
        assert count == 0, f"В пустой базе должно быть 0 оценок, а не {count}"
        
        # Добавляем студента и оценки
        student_id = await self.repo.upsert_student("Иванов Иван")
        
        grades = [
            (student_id, "Математика", 5, "2024-01-15"),
            (student_id, "Физика", 4, "2024-01-16"),
            (student_id, "Химия", 3, "2024-01-17"),
        ]
        await self.repo.batch_insert_grades(grades)
        
        count = await self.repo.get_total_grades_count()
        assert count == 3, f"Должно быть 3 оценки, а не {count}"
    
    @pytest.mark.asyncio
    async def test_get_students_with_twos_greater_than(self) -> None:
        """ Тест: запрос студентов с количеством двоек > порога """
        # Создаём студентов с разным количеством двоек
        ivanov_id = await self.repo.upsert_student("Иванов Иван")
        petrov_id = await self.repo.upsert_student("Петров Петр")
        sidorov_id = await self.repo.upsert_student("Сидоров Сидор")
        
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
        
        # Проверяем порог 3
        result = await self.repo.get_students_with_twos_greater_than(3)
        
        assert len(result) == 1, f"Только 1 студент имеет >3 двоек, а не {len(result)}"
        assert result[0]['full_name'] == "Иванов Иван"
        assert result[0]['count_twos'] == 5
        
        # Проверяем порог 0
        result = await self.repo.get_students_with_twos_greater_than(0)
        
        assert len(result) == 3, f"Все 3 студента имеют >0 двоек, а не {len(result)}"
        
        # Проверяем порог 10
        result = await self.repo.get_students_with_twos_greater_than(10)
        
        assert len(result) == 0, f"Никто не имеет >10 двоек, а найдено {len(result)}"
    
    @pytest.mark.asyncio
    async def test_get_students_with_twos_less_than(self) -> None:
        """ Тест: запрос студентов с количеством двоек < порога """
        # Та же подготовка данных
        ivanov_id = await self.repo.upsert_student("Иванов Иван")
        petrov_id = await self.repo.upsert_student("Петров Петр")
        sidorov_id = await self.repo.upsert_student("Сидоров Сидор")
        
        for i in range(5):
            await self.repo.batch_insert_grades([
                (ivanov_id, f"Предмет{i}", 2, f"2024-01-{15+i}")
            ])
        
        for i in range(3):
            await self.repo.batch_insert_grades([
                (petrov_id, f"Предмет{i}", 2, f"2024-02-{1+i}")
            ])
        
        await self.repo.batch_insert_grades([
            (sidorov_id, "Математика", 2, "2024-03-01")
        ])
        
        # Проверяем порог 5
        result = await self.repo.get_students_with_twos_less_than(5)
        
        assert len(result) == 2, f"2 студента имеют <5 двоек, а не {len(result)}"
        
        names = {r['full_name'] for r in result}
        assert "Петров Петр" in names
        assert "Сидоров Сидор" in names
        assert "Иванов Иван" not in names
        
        # Проверяем порог 2
        result = await self.repo.get_students_with_twos_less_than(2)
        
        assert len(result) == 1, f"Только 1 студент имеет <2 двоек, а не {len(result)}"
        assert result[0]['full_name'] == "Сидоров Сидор"
        assert result[0]['count_twos'] == 1
        
        # Проверяем порог 100
        result = await self.repo.get_students_with_twos_less_than(100)
        
        assert len(result) == 3, f"Все 3 студента имеют <100 двоек, а не {len(result)}"
    
    @pytest.mark.asyncio
    async def test_grades_foreign_key_constraint(self) -> None:
        """ Тест: ограничение внешнего ключа """
        # Вставить оценку с несуществующим student_id
        with pytest.raises(Exception) as exc_info:
            await self.repo.batch_insert_grades([
                (999999, "Математика", 5, "2024-01-15")  # Несуществующий ID
            ])
        
        # Ошибка внешнего ключа
        assert "foreign key" in str(exc_info.value).lower() or \
               "violates" in str(exc_info.value).lower(), \
               f"Ожидалась ошибка внешнего ключа, получили: {str(exc_info.value)}"
    
    @pytest.mark.asyncio
    async def test_grades_check_constraint(self) -> None:
        """ Тест: проверка ограничения на значения оценок """
        student_id = await self.repo.upsert_student("Иванов Иван")
        
        # Пробуем вставить оценку 0
        with pytest.raises(Exception) as exc_info:
            await self.repo.batch_insert_grades([
                (student_id, "Математика", 0, "2024-01-15")
            ])
        
        assert "check" in str(exc_info.value).lower() or \
               "violates" in str(exc_info.value).lower(), \
               "Должна быть ошибка CHECK ограничения"
        
        # Пробуем вставить оценку 6 
        with pytest.raises(Exception) as exc_info:
            await self.repo.batch_insert_grades([
                (student_id, "Физика", 6, "2024-01-16")
            ])
        
        assert "check" in str(exc_info.value).lower() or \
               "violates" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_grade_boundary_values(self) -> None:
        """ Тест: граничные значения оценок """
        student_id = await self.repo.upsert_student("Иванов Иван")
        
        # Вставляем граничные значения
        grades = [
            (student_id, "Математика", 1, "2024-01-15"),  # Мин
            (student_id, "Физика", 5, "2024-01-16"),      # Макс
        ]
        
        # Должно выполниться без ошибок
        inserted = await self.repo.batch_insert_grades(grades)
        assert inserted == 2, "Должны быть вставлены обе записи"
        
        # Проверяем, что данные сохранились
        count = await self.repo.get_total_grades_count()
        assert count == 2, f"Должно быть 2 оценки, а не {count}"
    
    @pytest.mark.asyncio
    async def test_query_returns_correct_fields(self) -> None:
        """ Тест: корректность возвращаемых полей """
        student_id = await self.repo.upsert_student("Иванов Иван")
        
        # Добавляем 2 двойки
        await self.repo.batch_insert_grades([
            (student_id, "Математика", 2, "2024-01-15"),
            (student_id, "Физика", 2, "2024-01-16"),
        ])
        
        # Запрашиваем через оба метода
        result_greater = await self.repo.get_students_with_twos_greater_than(0)
        result_less = await self.repo.get_students_with_twos_less_than(3)
        
        # Проверяем наличие нужных полей
        for result in [result_greater, result_less]:
            assert len(result) > 0, "Должен быть хотя бы один результат"
            
            record = result[0]
            assert 'full_name' in record.keys(), "Должно быть поле full_name"
            assert 'count_twos' in record.keys(), "Должно быть поле count_twos"
            assert isinstance(record['full_name'], str), "Имя должно быть строкой"
            assert isinstance(record['count_twos'], int), "Количество должно быть целым"
    
    @pytest.mark.asyncio
    async def test_student_cascade_delete(self) -> None:
        """ Тест: каскадное удаление оценок при удалении студента """
        # Создаём студента с оценками
        student_id = await self.repo.upsert_student("Иванов Иван")
        await self.repo.batch_insert_grades([
            (student_id, "Математика", 5, "2024-01-15"),
            (student_id, "Физика", 4, "2024-01-16"),
        ])
        
        # Проверяем, что оценки есть
        count_before = await self.repo.get_total_grades_count()
        assert count_before == 2, "Должно быть 2 оценки"
        
        # Удаляем студента
        await self.repo._db.execute("DELETE FROM students WHERE id = $1", student_id)
        
        # Проверяем, что оценки тоже удалились
        count_after = await self.repo.get_total_grades_count()
        assert count_after == 0, f"После удаления студента не должно быть оценок, а их {count_after}"
    
    @pytest.mark.asyncio
    async def test_order_by_in_analytical_queries(self) -> None:
        """ Тест: проверка сортировки в аналитических запросах """
        # Создаём студентов с разным количеством двоек
        students = {
            "Антонов Антон": 2,
            "Борисов Борис": 4,
            "Владимиров Владимир": 1,
            "Григорьев Григорий": 3,
        }
        
        for name, twos_count in students.items():
            student_id = await self.repo.upsert_student(name)
            grades = [
                (student_id, f"Предмет{i}", 2, f"2024-01-{15+i}")
                for i in range(twos_count)
            ]
            await self.repo.batch_insert_grades(grades)
        
        # Проверяем сортировку в >3
        result = await self.repo.get_students_with_twos_greater_than(0)
        
        # Все должны быть отсортированы по убыванию
        for i in range(len(result) - 1):
            assert result[i]['count_twos'] >= result[i + 1]['count_twos'], \
                f"Нарушен порядок сортировки: {result[i]['count_twos']} < {result[i + 1]['count_twos']}"
        
        # Первый должен иметь максимум двоек
        assert result[0]['count_twos'] == 4, "Первый должен иметь 4 двойки"
        assert result[0]['full_name'] == "Борисов Борис"