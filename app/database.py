from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

import asyncpg
from asyncpg.pool import Pool

from app.config import get_settings


class Database:
    
    def __init__(self) -> None:
        """Инициализация менеджера БД без активного подключения."""
        self._pool: Optional[Pool] = None 
        self._settings = get_settings() 
    
    def _parse_database_url(self) -> dict:
        """ Парсинг URL базы данных в параметры для asyncpg """
        url = self._settings.database_url
        
        if '://' in url:
            scheme, rest = url.split('://', 1)
            auth_host, _, db_name = rest.partition('/')
            
            if '@' in auth_host:
                user_pass, host_port = auth_host.split('@', 1)
                if ':' in user_pass:
                    user, password = user_pass.split(':', 1)
                else:
                    user = user_pass
                    password = ''
                
                if ':' in host_port:
                    host, port = host_port.split(':', 1)
                    port = int(port)
                else:
                    host = host_port
                    port = 5432
            else:
                user = ''
                password = ''
                host = 'localhost'
                port = 5432
            
            return {
                'host': host,
                'port': port,
                'user': user,
                'password': password,
                'database': db_name or self._settings.database_name
            }
        
        return {
            'host': self._settings.database_host,
            'port': self._settings.database_port,
            'user': self._settings.database_user,
            'password': self._settings.database_password,
            'database': self._settings.database_name
        }
    
    async def connect(self) -> None:
        """
        Создание пула соединений с базой данных
        
        Настройки пула:
            - min_size: мин число соединений
            - max_size: максимальное число соединений
            - command_timeout: таймаут выполнения команд
        """
        if not self._pool:
            params = self._parse_database_url()
            
            print(f"🔄 Подключение к БД: {params['host']}:{params['port']}/{params['database']}")
            
            self._pool = await asyncpg.create_pool(
                host=params['host'],
                port=params['port'],
                user=params['user'],
                password=params['password'],
                database=params['database'],
                min_size=self._settings.db_pool_min_size,
                max_size=self._settings.db_pool_max_size,
                command_timeout=60,
            )
            print("✅ Подключение к БД установлено")
    
    async def disconnect(self) -> None:
        """ Закрытие пула соединений """
        if self._pool:
            await self._pool.close()
            print("🔌 Подключение к БД закрыто")
    
    async def execute(self, query: str, *args) -> str:
        """ Выполнение SQL запроса без возврата данных """
        async with self._pool.acquire() as conn:
            return await conn.execute(query, *args)
    
    async def execute_many(self, query: str, records: list) -> None:
        """ Массовое выполнение одного запроса с разными параметрами """
        async with self._pool.acquire() as conn:
            await conn.executemany(query, records)
    
    async def fetch(self, query: str, *args) -> list:
        """ Получение всех строк результата запроса """
        async with self._pool.acquire() as conn:
            return await conn.fetch(query, *args)
    
    async def fetchrow(self, query: str, *args) -> Optional[asyncpg.Record]:
        """ Получение одной строки результата """
        async with self._pool.acquire() as conn:
            return await conn.fetchrow(query, *args)
    
    async def fetchval(self, query: str, *args):
        """ Получение одного значения из первой строки результата """
        async with self._pool.acquire() as conn:
            return await conn.fetchval(query, *args)



db = Database()


async def get_db() -> Database:
    """ Зависимость FastAPI для получения экземпляра базы данных """
    return db
