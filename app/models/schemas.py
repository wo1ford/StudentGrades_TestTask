from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class GradeRecord(BaseModel):
    """ Схема одной записи об оценке из CSV файла """
    
    full_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="ФИО студента"
    )
    
    subject: str = Field(
        default="Общий предмет",
        min_length=1,
        max_length=100,
        description="Название предмета"
    )
    
    grade: int = Field(
        ...,
        ge=1,
        le=5,
        description="Оценка от 1 до 5"
    )
    
    date: str = Field(
        ...,
        description="Дата в формате YYYY-MM-DD"
    )
    
    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('ФИО не может быть пустым')
        return ' '.join(v.split())
    
    @field_validator('date')
    @classmethod
    def validate_date(cls, v: str) -> str:
        try:
            datetime.strptime(v, '%Y-%m-%d')
            return v
        except ValueError:
            raise ValueError(f'Некорректный формат даты: {v}. Ожидается YYYY-MM-DD')
    
    @field_validator('grade', mode='before')
    @classmethod
    def validate_grade(cls, v):
        if isinstance(v, str):
            v = v.strip()
        return int(v)


class UploadResponse(BaseModel):
    status: str = Field(..., description="Статус операции")
    records_loaded: int = Field(..., description="Количество загруженных записей")
    students: int = Field(..., description="Количество уникальных студентов")
    message: Optional[str] = Field(None, description="Дополнительное сообщение")


class StudentWithTwos(BaseModel):
    full_name: str = Field(..., description="ФИО студента")
    count_twos: int = Field(..., description="Количество двоек")


class ErrorResponse(BaseModel):
    status: str = Field("error", description="Статус ошибки")
    message: str = Field(..., description="Сообщение об ошибке")
    details: Optional[dict] = Field(None, description="Детали ошибки")
