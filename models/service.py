from database import Database
import logging
from utils import format_price

logger = logging.getLogger(__name__)

class ServiceModel:
    @staticmethod
    def get_all():
        """Получение всех активных услуг"""
        try:
            with Database.get_cursor() as cursor:
                cursor.execute("""
                    SELECT * FROM services 
                    WHERE is_active = 1 
                    ORDER BY service_id
                """)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка при получении услуг: {e}")
            return []
    
    @staticmethod
    def get_by_id(service_id):
        """Получение услуги по ID"""
        try:
            with Database.get_cursor() as cursor:
                cursor.execute("""
                    SELECT * FROM services 
                    WHERE id = %s AND is_active = 1
                """, (service_id,))
                return cursor.fetchone()
        except Exception as e:
            logger.error(f"Ошибка при получении услуги: {e}")
            return None
    
    @staticmethod
    def get_required_documents(service_id):
        """Получение необходимых документов для услуги"""
        service = ServiceModel.get_by_id(service_id)
        if not service:
            return "Не указано"
        
        # Маппинг документов по типу услуги
        docs_map = {
            1: "📄 Паспорт\n📄 СНИЛС\n📄 Выписка из ЕГРН на земельный участок",
            2: "📄 Кадастровая выписка (не старше 1 месяца)",
            3: "📄 Паспорт\n📄 СНИЛС\n📄 Электронная подпись (при наличии)",
            4: "📄 Техническое задание\n📄 Правоустанавливающие документы",
            5: "📄 Паспорт\n📄 СНИЛС\n📄 Выписка из ЕГРН",
            6: "📄 Паспорт\n📄 СНИЛС\n📄 Выписка из ЕГРН\n📄 КПТ",
            7: "📄 Полный пакет документов для согласования"
        }
        
        return docs_map.get(service['service_id'], "📄 Паспорт\n📄 СНИЛС\n📄 Правоустанавливающие документы")
    
    @staticmethod
    def format_service_info(service):
        """Форматирование информации об услуге"""
        if not service:
            return "Услуга не найдена"
        
        price = format_price(service['price'])
        
        info = f"""
<b>{service['name']}</b>

💰 Цена: {price}

📝 Описание:
{service.get('description', 'Описание отсутствует')}

📋 Необходимые документы:
{ServiceModel.get_required_documents(service['id'])}

⏰ Сроки выполнения: 3-7 рабочих дней
"""
        return info
    
    @staticmethod
    def add_to_cart(user_id, service_id, quantity=1):
        """Добавление услуги в корзину"""
        try:
            with Database.get_cursor() as cursor:
                # Проверяем, есть ли уже эта услуга в корзине
                cursor.execute("""
                    SELECT id FROM cart 
                    WHERE user_id = %s AND service_id = %s
                """, (user_id, service_id))
                
                existing = cursor.fetchone()
                
                if existing:
                    cursor.execute("""
                        UPDATE cart 
                        SET quantity = quantity + %s 
                        WHERE id = %s
                    """, (quantity, existing['id']))
                else:
                    cursor.execute("""
                        INSERT INTO cart (user_id, service_id, quantity)
                        VALUES (%s, %s, %s)
                    """, (user_id, service_id, quantity))
                
                return True
        except Exception as e:
            logger.error(f"Ошибка при добавлении в корзину: {e}")
            return False
    
    @staticmethod
    def remove_from_cart(user_id, service_id=None, cart_item_id=None):
        """Удаление из корзины"""
        try:
            with Database.get_cursor() as cursor:
                if cart_item_id:
                    cursor.execute("DELETE FROM cart WHERE id = %s AND user_id = %s", 
                                 (cart_item_id, user_id))
                elif service_id:
                    cursor.execute("DELETE FROM cart WHERE service_id = %s AND user_id = %s", 
                                 (service_id, user_id))
                else:
                    cursor.execute("DELETE FROM cart WHERE user_id = %s", (user_id,))
                return True
        except Exception as e:
            logger.error(f"Ошибка при удалении из корзины: {e}")
            return False