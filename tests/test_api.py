import io
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient


class TestUploadGradesAPI:

    
    @pytest.mark.asyncio
    async def test_upload_valid_csv(self, client: AsyncClient) -> None:
        """ Тест: успешная загрузка валидного CSV через API """
        csv_content = "full_name,subject,grade,date\n"
        csv_content += "Иванов Иван,Математика,5,2024-01-15\n"
        csv_content += "Петров Петр,Физика,4,2024-01-16\n"
        
        # Создаём запрос
        files = {'file': ('test.csv', io.BytesIO(csv_content.encode('utf-8')), 'text/csv')}
        response = await client.post("/api/v1/upload-grades", files=files)
        
        assert response.status_code == 200, f"Ожидался 200, получили {response.status_code}"
        data = response.json()
        assert data['status'] == 'ok'
        assert data['records_loaded'] == 2  # Две записи
        assert data['students'] == 2  # Два студента
    
    @pytest.mark.asyncio
    async def test_upload_non_csv_file(self, client: AsyncClient) -> None:
        """ Тест: загрузка файла не CSV формата отклоняется """
        files = {'file': ('test.txt', io.BytesIO(b'Not a CSV'), 'text/plain')}
        response = await client.post("/api/v1/upload-grades", files=files)
        
        assert response.status_code == 400
        assert "только CSV" in response.json()['detail'].lower()
    
    @pytest.mark.asyncio
    async def test_upload_empty_file(self, client: AsyncClient) -> None:
        """ Тест: загрузка пустого файла отклоняется """
        files = {'file': ('empty.csv', io.BytesIO(b''), 'text/csv')}
        response = await client.post("/api/v1/upload-grades", files=files)
        
        assert response.status_code == 400
        assert "пуст" in response.json()['detail'].lower()
    
    @pytest.mark.asyncio
    async def test_upload_missing_columns(self, client: AsyncClient) -> None:
        """ Тест: CSV без обязательных колонок отклоняется """
        csv_content = "full_name,grade,date\n"  # Нет subject
        csv_content += "Иванов Иван,5,2024-01-15\n"
        
        files = {'file': ('test.csv', io.BytesIO(csv_content.encode('utf-8')), 'text/csv')}
        response = await client.post("/api/v1/upload-grades", files=files)
        
        assert response.status_code == 400
        assert "обязательные колонки" in response.json()['detail'].lower()
    
    @pytest.mark.asyncio
    async def test_upload_large_file_rejection(self, client: AsyncClient) -> None:
        """ Тест: слишком большой файл отклоняется """
        # Создаём файл больше 10 МБ
        large_content = b"x" * (11 * 1024 * 1024)  # 11 МБ
        
        files = {'file': ('large.csv', io.BytesIO(large_content), 'text/csv')}
        response = await client.post("/api/v1/upload-grades", files=files)
        
        assert response.status_code == 413  # Request Entity Too Large
        assert "слишком большой" in response.json()['detail'].lower()


class TestAnalyticsAPI:
    """ Тесты для аналитических ручек API """
    
    @pytest_asyncio.fixture(autouse=True)
    async def setup_data(self, client: AsyncClient) -> None:
        """ Загрузка тестовых данных перед каждым аналитическим тестом """
        csv_content = "full_name,subject,grade,date\n"
        
        # Студент с 5 двойками (попадёт в >3, не попадёт в <5)
        for i in range(5):
            csv_content += f"Иванов Иван,Предмет{i},2,2024-01-{15+i}\n"
        
        # Студент с 3 двойками (не попадёт никуда - пограничный случай)
        for i in range(3):
            csv_content += f"Петров Петр,Предмет{i},2,2024-02-{1+i}\n"
        
        # Студент с 2 двойками (не попадёт в >3, попадёт в <5)
        for i in range(2):
            csv_content += f"Сидоров Сидор,Предмет{i},2,2024-03-{1+i}\n"
        
        files = {'file': ('test.csv', io.BytesIO(csv_content.encode('utf-8')), 'text/csv')}
        await client.post("/api/v1/upload-grades", files=files)
    
    @pytest.mark.asyncio
    async def test_more_than_3_twos(self, client: AsyncClient) -> None:
        """ Тест: получение студентов с >3 двойками """
        response = await client.get("/api/v1/students/more-than-3-twos")
        
        assert response.status_code == 200
        data = response.json()
        
        # Должен быть только один студент
        assert len(data) == 1, f"Ожидался 1 студент, получили {len(data)}"
        assert data[0]['full_name'] == "Иванов Иван"
        assert data[0]['count_twos'] == 5
    
    @pytest.mark.asyncio
    async def test_less_than_5_twos(self, client: AsyncClient) -> None:
        """ Тест: получение студентов с <5 двойками """
        response = await client.get("/api/v1/students/less-than-5-twos")
        
        assert response.status_code == 200
        data = response.json()
        
        # Должно быть два студента
        assert len(data) == 2, f"Ожидалось 2 студента, получили {len(data)}"
        
        # Проверяем что оба студента присутствуют
        students = {s['full_name']: s['count_twos'] for s in data}
        assert 'Петров Петр' in students
        assert 'Сидоров Сидор' in students
        
        # Иванова быть не должно
        assert students.get('Иванов Иван') is None
    
    @pytest.mark.asyncio
    async def test_empty_database(self, client: AsyncClient) -> None:
        """ Тест: запросы к пустой базе данных """
        pass


class TestHealthCheck:
    
    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient) -> None:
        """ Тест: возвращает статус healthy """
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'