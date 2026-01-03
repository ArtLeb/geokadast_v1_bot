import mysql.connector
from mysql.connector import Error, pooling
from config import Config
from contextlib import contextmanager

class Database:
    _connection_pool = None
    
    @classmethod
    def initialize_pool(cls):
        if cls._connection_pool is None:
            try:
                cls._connection_pool = pooling.MySQLConnectionPool(
                    pool_name="geokadast_pool",
                    pool_size=5,
                    pool_reset_session=True,
                    host=Config.DB_HOST,
                    user=Config.DB_USER,
                    password=Config.DB_PASSWORD,
                    database=Config.DB_NAME,
                    port=Config.DB_PORT
                )
                print("Пул соединений с БД инициализирован")
            except Error as e:
                print(f"Ошибка инициализации пула: {e}")
    
    @classmethod
    @contextmanager
    def get_connection(cls):
        if cls._connection_pool is None:
            cls.initialize_pool()
        
        connection = cls._connection_pool.get_connection()
        try:
            yield connection
        finally:
            connection.close()
    
    @classmethod
    @contextmanager
    def get_cursor(cls, connection=None, dictionary=True):
        if connection:
            cursor = connection.cursor(dictionary=dictionary)
            try:
                yield cursor
            finally:
                cursor.close()
        else:
            with cls.get_connection() as conn:
                cursor = conn.cursor(dictionary=dictionary)
                try:
                    yield cursor
                finally:
                    cursor.close()

# Инициализация при импорте
Database.initialize_pool()