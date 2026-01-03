from database import Database
from datetime import datetime
from config import Config
import logging

logger = logging.getLogger(__name__)

class UserModel:
    @staticmethod
    def get_or_create(telegram_id, username=None, first_name=None, last_name=None):
        """Получение или создание пользователя"""
        try:
            with Database.get_cursor() as cursor:
                # Проверяем существование пользователя
                cursor.execute(
                    "SELECT * FROM users WHERE telegram_id = %s",
                    (telegram_id,)
                )
                user = cursor.fetchone()
                
                if user:
                    # Обновляем последнюю активность
                    cursor.execute(
                        "UPDATE users SET last_active = NOW() WHERE id = %s",
                        (user['id'],)
                    )
                    return user
                
                # Создаем нового пользователя
                cursor.execute("""
                    INSERT INTO users 
                    (telegram_id, username, first_name, last_name, registration_date, last_active)
                    VALUES (%s, %s, %s, %s, NOW(), NOW())
                """, (telegram_id, username, first_name, last_name))
                
                user_id = cursor.lastrowid
                
                # Получаем созданного пользователя
                cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                return cursor.fetchone()
                
        except Exception as e:
            logger.error(f"Ошибка при создании пользователя: {e}")
            return None
    
    @staticmethod
    def get_by_id(user_id):
        """Получение пользователя по ID"""
        try:
            with Database.get_cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM users WHERE id = %s",
                    (user_id,)
                )
                return cursor.fetchone()
        except Exception as e:
            logger.error(f"Ошибка при получении пользователя: {e}")
            return None
    
    @staticmethod
    def update_profile(user_id, phone=None, email=None):
        """Обновление профиля пользователя"""
        try:
            with Database.get_cursor() as cursor:
                update_fields = []
                params = []
                
                if phone:
                    update_fields.append("phone = %s")
                    params.append(phone)
                if email:
                    update_fields.append("email = %s")
                    params.append(email)
                
                if update_fields:
                    params.append(user_id)
                    query = f"""
                        UPDATE users 
                        SET {', '.join(update_fields)}
                        WHERE id = %s
                    """
                    cursor.execute(query, tuple(params))
                    return True
            return False
        except Exception as e:
            logger.error(f"Ошибка при обновлении профиля: {e}")
            return False
    
    @staticmethod
    def get_engineers():
        """Получение списка инженеров (админы и инженеры)"""
        try:
            with Database.get_cursor() as cursor:
                cursor.execute("""
                    SELECT * FROM users 
                    WHERE is_admin = 1 
                    OR telegram_id IN (SELECT DISTINCT assigned_to FROM support_tickets)
                    ORDER BY first_name, last_name
                """)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка при получении инженеров: {e}")
            return []
    
    @staticmethod
    def is_admin(user_id):
        """Проверка, является ли пользователь администратором"""
        return user_id in Config.ADMIN_IDS
    
    @staticmethod

    def get_user_stats(user_id):
        """Получение статистики пользователя"""
        try:
            with Database.get_cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_orders,
                        SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_orders,
                        SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_orders,
                        SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) as in_progress_orders,
                        SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled_orders,
                        COALESCE(SUM(total_amount), 0) as total_spent
                    FROM orders 
                    WHERE user_id = %s
                """, (user_id,))
                result = cursor.fetchone()
                
                # Если результат None, возвращаем нулевые значения
                if result:
                    return {
                        'total_orders': result['total_orders'] or 0,
                        'completed_orders': result['completed_orders'] or 0,
                        'pending_orders': result['pending_orders'] or 0,
                        'in_progress_orders': result['in_progress_orders'] or 0,
                        'cancelled_orders': result['cancelled_orders'] or 0,
                        'total_spent': result['total_spent'] or 0
                    }
                else:
                    return {
                        'total_orders': 0,
                        'completed_orders': 0,
                        'pending_orders': 0,
                        'in_progress_orders': 0,
                        'cancelled_orders': 0,
                        'total_spent': 0
                    }
        except Exception as e:
            logger.error(f"Ошибка при получении статистики пользователя: {e}")
            return {
                'total_orders': 0,
                'completed_orders': 0,
                'pending_orders': 0,
                'in_progress_orders': 0,
                'cancelled_orders': 0,
                'total_spent': 0
            }