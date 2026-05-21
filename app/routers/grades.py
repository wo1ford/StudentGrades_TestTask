from typing import List

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status

from app.database import Database, get_db
from app.services.csv_processor import CSVProcessor
from app.services.analytics import AnalyticsService
from app.models.schemas import (
    UploadResponse,
    StudentWithTwos,
    ErrorResponse
)
from app.config import get_settings

# Создадим роутер с префиксом и тегом
router = APIRouter(prefix="/api/v1", tags=["grades"])


@router.post(
    "/upload-grades",
    response_model=UploadResponse,  # Автоматическая валидация ответа
    status_code=status.HTTP_200_OK
)
async def upload_grades(
    file: UploadFile = File(...),  
    db: Database = Depends(get_db)  
) -> UploadResponse:
    """
    Загрузка CSV файла с оценками студентов.
    
    return -> Статистика загрузки: количество записей и студентов
        
    Исключения:
        - HTTPException 400: Проблемы с файлом (формат, валидация)
        - HTTPException 413: Файл слишком большой
        - HTTPException 500: Внутренняя ошибка сервера
    """
    settings = get_settings()
    
    # Проверка расширения файла
    if not file.filename or not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Разрешены только CSV файлы"
        )
    
    # Чтение содержимого файла
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ошибка чтения файла: {str(e)}"
        )
    
    # Проверка размера файла
    if len(content) > settings.max_file_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Файл слишком большой. Максимальный размер: {settings.max_file_size / 1024 / 1024}MB"
        )
    
    # Проверка на пустой файл
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пустой файл"
        )
    
    # Обработка файла через сервисный слой
    try:
        processor = CSVProcessor(db, settings.batch_size)
        records_loaded, unique_students, errors = await processor.process_file(
            content, 
            file.filename
        )
    except ValueError as e:
        # Ошибки валидации на уровне бизнес-логики
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        # Неожиданные ошибки
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка обработки файла: {str(e)}"
        )
    
    # Формируем успешный ответ
    return UploadResponse(
        status="ok",
        records_loaded=records_loaded,
        students=unique_students,
        message=f"Ошибок: {len(errors)}" if errors else None
    )


@router.get(
    "/students/more-than-3-twos",
    response_model=List[StudentWithTwos]
)
async def get_students_more_than_3_twos(db: Database = Depends(get_db)) -> List[StudentWithTwos]:
    """ Список студентов с количеством двоек > 3 """
    service = AnalyticsService(db)
    return await service.get_students_more_than_three_twos()


@router.get(
    "/students/less-than-5-twos",
    response_model=List[StudentWithTwos]
)
async def get_students_less_than_5_twos(db: Database = Depends(get_db)) -> List[StudentWithTwos]:
    """ Список студентов с количеством двоек < 5 """
    service = AnalyticsService(db)
    return await service.get_students_less_than_five_twos()