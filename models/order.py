from database import Database
from datetime import datetime, timedelta
import logging
from utils import generate_order_number, format_price, format_date
from decimal import Decimal

logger = logging.getLogger(__name__)

class OrderModel:
    @staticmethod
    def create_order(user_id, service_id, appointment_date, engineer_id=None, 
                    payment_method='cash', payment_phone=None):
        """Создание нового заказа"""
        try:
            with Database.get_connection() as connection:
                with connection.cursor(dictionary=True) as cursor:
                    # Получаем услугу
                    cursor.execute("""
                        SELECT price, name FROM services WHERE id = %s
                    """, (service_id,))
                    service = cursor.fetchone()
                    
                    if not service:
                        return None
                    
                    # Генерируем номер заказа
                    order_number = generate_order_number()
                    
                    # Создаем заказ
                    cursor.execute("""
                        INSERT INTO orders 
                        (user_id, order_number, total_amount, status, 
                         payment_method, payment_phone, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, NOW())
                    """, (user_id, order_number, service['price'], 'pending', 
                          payment_method, payment_phone))
                    
                    order_id = cursor.lastrowid
                    
                    # Добавляем услугу в заказ
                    cursor.execute("""
                        INSERT INTO order_items 
                        (order_id, service_id, service_name, quantity, price)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (order_id, service_id, service['name'], 1, service['price']))
                    
                    # Очищаем корзину (если там была эта услуга)
                    cursor.execute("""
                        DELETE FROM cart 
                        WHERE user_id = %s AND service_id = %s
                    """, (user_id, service_id))
                    
                    # Создаем уведомление для администратора
                    cursor.execute("""
                        INSERT INTO notifications 
                        (user_id, notification_type, title, message, related_id, is_read)
                        VALUES (%s, 'order_status', 'Новый заказ', 
                                %s, %s, 0)
                    """, (user_id, f'Создан новый заказ #{order_number}', order_id))
                    
                    # Получаем созданный заказ с полной информацией
                    cursor.execute("""
                        SELECT * FROM orders WHERE id = %s
                    """, (order_id,))
                    order = cursor.fetchone()
                    
                    connection.commit()
                    
                    return order
                    
        except Exception as e:
            logger.error(f"Ошибка при создании заказа: {e}")
            return None
    
    @staticmethod
    def get_user_orders(user_id, status_filter=None):
        """Получение заказов пользователя"""
        try:
            with Database.get_cursor() as cursor:
                query = """
                    SELECT o.*, 
                           GROUP_CONCAT(oi.service_name SEPARATOR ', ') as services,
                           COUNT(oi.id) as items_count
                    FROM orders o
                    LEFT JOIN order_items oi ON o.id = oi.order_id
                    WHERE o.user_id = %s
                """
                
                params = [user_id]
                
                if status_filter and status_filter != 'all':
                    query += " AND o.status = %s"
                    params.append(status_filter)
                
                query += " GROUP BY o.id ORDER BY o.created_at DESC"
                
                cursor.execute(query, tuple(params))
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка при получении заказов: {e}")
            return []
    
    @staticmethod
    def get_order_details(order_id):
        """Получение деталей заказа"""
        try:
            with Database.get_cursor() as cursor:
                # Получаем информацию о заказе
                cursor.execute("""
                    SELECT o.*, 
                           u.first_name, u.last_name, u.phone,
                           CONCAT(u.first_name, ' ', u.last_name) as user_name
                    FROM orders o
                    JOIN users u ON o.user_id = u.id
                    WHERE o.id = %s
                """, (order_id,))
                order = cursor.fetchone()
                
                if order:
                    # Получаем элементы заказа
                    cursor.execute("""
                        SELECT oi.*, s.description
                        FROM order_items oi
                        LEFT JOIN services s ON oi.service_id = s.id
                        WHERE oi.order_id = %s
                    """, (order_id,))
                    order['items'] = cursor.fetchall()
                
                return order
        except Exception as e:
            logger.error(f"Ошибка при получении деталей заказа: {e}")
            return None
    
    @staticmethod
    def update_status(order_id, status, changed_by=None, reason=None):
        """Обновление статуса заказа"""
        try:
            with Database.get_connection() as connection:
                with connection.cursor(dictionary=True) as cursor:
                    # Получаем текущий статус
                    cursor.execute("SELECT status FROM orders WHERE id = %s", (order_id,))
                    current = cursor.fetchone()
                    
                    if not current:
                        return False
                    
                    # Обновляем статус
                    cursor.execute("""
                        UPDATE orders 
                        SET status = %s,
                            completed_at = CASE WHEN %s = 'completed' THEN NOW() ELSE completed_at END
                        WHERE id = %s
                    """, (status, status, order_id))
                    
                    # Добавляем в историю
                    cursor.execute("""
                        INSERT INTO order_status_history 
                        (order_id, old_status, new_status, changed_by, reason)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (order_id, current['status'], status, changed_by, reason))
                    
                    # Создаем уведомление для пользователя
                    cursor.execute("""
                        SELECT user_id FROM orders WHERE id = %s
                    """, (order_id,))
                    order_user = cursor.fetchone()
                    
                    if order_user:
                        status_text = {
                            'paid': 'оплачен',
                            'in_progress': 'взят в работу',
                            'completed': 'завершен',
                            'cancelled': 'отменен'
                        }.get(status, 'обновлен')
                        
                        cursor.execute("""
                            INSERT INTO notifications 
                            (user_id, notification_type, title, message, related_id)
                            VALUES (%s, 'order_status', 'Статус заказа обновлен',
                                    %s, %s)
                        """, (order_user['user_id'], 
                              f'Статус вашего заказа #{order_id} {status_text}', 
                              order_id))
                    
                    connection.commit()
                    return True
                    
        except Exception as e:
            logger.error(f"Ошибка при обновлении статуса: {e}")
            return False
    
    @staticmethod
    def get_cart_items(user_id):
        """Получение элементов корзины"""
        try:
            with Database.get_cursor() as cursor:
                cursor.execute("""
                    SELECT c.*, s.name, s.price, s.description
                    FROM cart c
                    JOIN services s ON c.service_id = s.id
                    WHERE c.user_id = %s
                    ORDER BY c.added_at DESC
                """, (user_id,))
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка при получении корзины: {e}")
            return []
    
    @staticmethod
    def format_order_info(order):
        """Форматирование информации о заказе"""
        if not order:
            return "Заказ не найден"
        
        # Безопасное получение статуса
        status = order.get('status', 'pending')
        
        status_emoji = {
            'pending': '⏳',
            'paid': '✅',
            'in_progress': '🚧',
            'completed': '🏁',
            'cancelled': '❌'
        }.get(status, '❓')
        
        payment_method = {
            'cash': '💵 Наличные',
            'bank_transfer': '🏦 Перевод',
            'transfer': '🏦 Перевод'
        }.get(order.get('payment_method', 'cash'), 'Не указан')
        
        created = format_date(order.get('created_at')) if order.get('created_at') else "Не указана"
        
        info = f"""
<b>Заказ #{order.get('order_number', 'N/A')}</b>
{status_emoji} Статус: {OrderModel.get_status_text(status)}

💰 Сумма: {format_price(order.get('total_amount', 0))}
💳 Способ оплаты: {payment_method}

📅 Создан: {created}
"""
        
        if order.get('completed_at'):
            completed = format_date(order.get('completed_at'))
            info += f"\n🏁 Завершен: {completed}"
        
        if order.get('services'):
            info += f"\n📦 Услуги:\n{order['services']}"
        
        return info
    
    @staticmethod
    def get_status_text(status):
        """Текстовое описание статуса"""
        if not status:
            return "Неизвестно"
        
        statuses = {
            'pending': '⏳ Ожидает оплаты',
            'paid': '✅ Оплачен',
            'in_progress': '🚧 В работе',
            'completed': '✅ Завершен',
            'cancelled': '❌ Отменен'
        }
        return statuses.get(status, 'Неизвестно')