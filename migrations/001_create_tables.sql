-- Создание таблицы студентов
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(full_name)
);

-- Создание таблицы оценок
CREATE TABLE IF NOT EXISTS grades (
    id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(100) NOT NULL,
    grade INTEGER NOT NULL CHECK (grade >= 1 AND grade <= 5),
    date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индексы для оптимизации запросов
-- B-tree индекс для быстрых JOIN и поиска по student_id
CREATE INDEX IF NOT EXISTS idx_grades_student_id ON grades(student_id);

-- Индекс для фильтрации по оценкам
CREATE INDEX IF NOT EXISTS idx_grades_grade ON grades(grade);

-- Составной индекс для запросов, фильтрующих по оценке и группирующих по студенту
CREATE INDEX IF NOT EXISTS idx_grades_grade_student ON grades(grade, student_id);

-- Индекс для быстрого поиска студентов по имени
CREATE INDEX IF NOT EXISTS idx_students_full_name ON students(full_name);

-- Составной индекс для аналитических запросов с фильтрацией по дате
CREATE INDEX IF NOT EXISTS idx_grades_grade_student_date ON grades(grade, student_id, date);