import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN = os.getenv("BOT_TOKEN")
    DB_HOST = os.getenv("DB_HOST")
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME = os.getenv("DB_NAME")
    DB_PORT = int(os.getenv("DB_PORT", 3306))
    ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS", "").split(",")))
    T_BANK_PHONE = os.getenv("T_BANK_PHONE")
    
    # Константы статусов
    ORDER_STATUSES = {
        'pending': '⏳ Ожидает',
        'paid': '✅ Оплачен',
        'in_progress': '🚧 В работе',
        'completed': '✅ Завершен',
        'cancelled': '❌ Отменен'
    }
    
    # Константы ролей
    ROLES = {
        'user': 'Пользователь',
        'engineer': 'Инженер',
        'admin': 'Администратор'
    }