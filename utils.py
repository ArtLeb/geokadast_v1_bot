from datetime import datetime, timedelta
from decimal import Decimal
from config import Config
import re
import logging

logger = logging.getLogger(__name__)

def format_price(price):
    """Форматирование цены"""
    try:
        if price is None:
            return "0,00₽"
        
        if isinstance(price, Decimal):
            return f"{price:,.2f}₽".replace(",", " ").replace(".", ",")
        
        # Преобразуем в Decimal для безопасности
        price_decimal = Decimal(str(price))
        return f"{price_decimal:,.2f}₽".replace(",", " ").replace(".", ",")
    except Exception as e:
        logger.error(f"Ошибка форматирования цены {price}: {e}")
        return "0,00₽"

def format_date(date_str):
    """Форматирование даты"""
    if not date_str:
        return "Не указано"
    
    try:
        if isinstance(date_str, str):
            # Пробуем разные форматы дат
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%fZ"
            ]
            
            date = None
            for fmt in formats:
                try:
                    date = datetime.strptime(date_str, fmt)
                    break
                except ValueError:
                    continue
            
            if not date:
                return date_str
        else:
            date = date_str
        
        months = [
            "января", "февраля", "марта", "апреля", "мая", "июня",
            "июля", "августа", "сентября", "октября", "ноября", "декабря"
        ]
        
        return f"{date.day} {months[date.month-1]} {date.year} в {date.strftime('%H:%M')}"
    except Exception as e:
        logger.error(f"Ошибка форматирования даты {date_str}: {e}")
        return str(date_str)

def validate_phone(phone):
    """Валидация номера телефона"""
    phone = re.sub(r'[^\d+]', '', phone)
    if phone.startswith('8'):
        phone = '+7' + phone[1:]
    elif phone.startswith('7'):
        phone = '+' + phone
    
    if len(phone) == 12 and phone.startswith('+7'):
        return phone
    return None

def get_order_status_text(status):
    """Получение текстового описания статуса"""
    status_map = {
        'pending': '⏳ Ожидает оплаты/подтверждения',
        'paid': '✅ Оплачен, ожидает начала работ',
        'in_progress': '🚧 В работе',
        'completed': '✅ Завершен',
        'cancelled': '❌ Отменен'
    }
    return status_map.get(status, '❓ Неизвестный статус')

def calculate_order_total(services):
    """Расчет общей суммы заказа"""
    total = Decimal('0')
    for service in services:
        price = service.get('price', 0)
        if isinstance(price, (int, float, Decimal)):
            total += Decimal(str(price))
    return total

def generate_order_number():
    """Генерация номера заказа"""
    import random
    timestamp = datetime.now().strftime("%Y%m%d")
    random_num = random.randint(1000, 9999)
    return f"ORD{timestamp}{random_num}"

def escape_markdown(text):
    """Экранирование символов Markdown"""
    if not text:
        return ""
    escape_chars = r'\_*[]()~`>#+-=|{}.!'
    return ''.join(['\\' + char if char in escape_chars else char for char in str(text)])

def split_message(text, max_length=4000):
    """Разделение длинных сообщений"""
    if len(text) <= max_length:
        return [text]
    
    parts = []
    while text:
        if len(text) <= max_length:
            parts.append(text)
            break
        
        # Ищем последний перенос строки или точку
        split_pos = text.rfind('\n', 0, max_length)
        if split_pos == -1:
            split_pos = text.rfind('. ', 0, max_length)
            if split_pos != -1:
                split_pos += 1
        
        if split_pos == -1:
            split_pos = max_length
        
        parts.append(text[:split_pos].strip())
        text = text[split_pos:].strip()
    
    return parts