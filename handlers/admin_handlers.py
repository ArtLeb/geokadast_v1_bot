from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler, MessageHandler, filters
from models.user import UserModel
from models.order import OrderModel
from models.service import ServiceModel
from keyboards import *
from utils import *
from database import Database
import logging

logger = logging.getLogger(__name__)

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Панель администратора"""
    user = update.effective_user
    
    if not UserModel.is_admin(user.id):
        await update.message.reply_text("❌ У вас нет доступа к этой команде.")
        return
    
    admin_text = f"""
⚙️ <b>Панель администратора</b>

👤 Администратор: {user.first_name}
🆔 ID: {user.id}

<b>Доступные действия:</b>
📊 <b>Статистика</b> - общая статистика бота
📦 <b>Заказы</b> - управление заказами
📋 <b>Услуги</b> - управление услугами
👥 <b>Пользователи</b> - управление пользователями
🔔 <b>Уведомления</b> - отправка уведомлений
📈 <b>Аналитика</b> - аналитика работы бота
"""
    
    await update.message.reply_text(
        admin_text,
        reply_markup=get_admin_keyboard(),
        parse_mode='HTML'
    )

async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка callback'ов админ-панели"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    
    if not UserModel.is_admin(user.id):
        await query.edit_message_text("❌ У вас нет доступа.")
        return
    
    if query.data == 'admin_stats':
        await show_admin_stats(update, context)
    
    elif query.data == 'admin_orders':
        await show_admin_orders(update, context)
    
    elif query.data == 'admin_services':
        await show_admin_services(update, context)
    
    elif query.data == 'back_to_admin':
        await admin_panel_callback(update, context)
    
    elif query.data == 'orders_all':
        await show_all_orders(update, context)
    
    elif query.data.startswith('order_detail_'):
        order_id = int(query.data.split('_')[2])
        await show_order_detail(update, context, order_id)

async def show_admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать статистику"""
    query = update.callback_query
    
    try:
        with Database.get_cursor() as cursor:
            # Общая статистика
            cursor.execute("""
                SELECT 
                    COUNT(DISTINCT u.id) as total_users,
                    COUNT(DISTINCT CASE WHEN u.is_admin = 1 THEN u.id END) as total_admins,
                    COUNT(DISTINCT s.id) as total_services,
                    COUNT(DISTINCT o.id) as total_orders,
                    COALESCE(SUM(o.total_amount), 0) as total_revenue,
                    COUNT(DISTINCT CASE WHEN o.status = 'completed' THEN o.id END) as completed_orders,
                    COUNT(DISTINCT CASE WHEN o.status = 'pending' THEN o.id END) as pending_orders
                FROM users u, services s, orders o
                WHERE s.is_active = 1
            """)
            
            stats = cursor.fetchone()
            
            # Статистика по дням
            cursor.execute("""
                SELECT 
                    DATE(o.created_at) as date,
                    COUNT(*) as orders_count,
                    COALESCE(SUM(o.total_amount), 0) as daily_revenue
                FROM orders o
                WHERE o.created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                GROUP BY DATE(o.created_at)
                ORDER BY date DESC
            """)
            
            daily_stats = cursor.fetchall()
            
            stats_text = f"""
📊 <b>Общая статистика</b>

👥 Пользователи: {stats['total_users']}
👑 Администраторы: {stats['total_admins']}
📦 Услуги: {stats['total_services']}
📋 Всего заказов: {stats['total_orders']}
💰 Общая выручка: {format_price(stats['total_revenue'])}
✅ Завершено: {stats['completed_orders']}
⏳ Ожидает: {stats['pending_orders']}

📈 <b>Статистика за 7 дней:</b>
"""
            
            for day in daily_stats:
                date_str = day['date'].strftime('%d.%m.%Y') if day['date'] else 'Нет данных'
                stats_text += f"\n{date_str}: {day['orders_count']} заказов, {format_price(day['daily_revenue'])}"
            
            await query.edit_message_text(
                stats_text,
                reply_markup=get_admin_keyboard(),
                parse_mode='HTML'
            )
            
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        await query.edit_message_text(
            "❌ Произошла ошибка при получении статистики.",
            reply_markup=get_admin_keyboard()
        )

async def show_admin_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать управление заказами"""
    query = update.callback_query
    await query.edit_message_text(
        "📦 <b>Управление заказами</b>\n\nВыберите категорию:",
        reply_markup=get_admin_orders_keyboard(),
        parse_mode='HTML'
    )

async def show_all_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать все заказы"""
    query = update.callback_query
    
    try:
        with Database.get_cursor() as cursor:
            cursor.execute("""
                SELECT o.*, u.first_name, u.last_name 
                FROM orders o
                LEFT JOIN users u ON o.user_id = u.id
                ORDER BY o.created_at DESC
                LIMIT 50
            """)
            
            orders = cursor.fetchall()
            
            if not orders:
                await query.edit_message_text(
                    "📭 Заказов не найдено.",
                    reply_markup=get_admin_orders_keyboard()
                )
                return
            
            orders_text = "📦 <b>Последние 50 заказов:</b>\n\n"
            
            for order in orders:
                status = OrderModel.get_status_text(order['status'])
                user_name = f"{order['first_name']} {order['last_name']}" if order['first_name'] else f"ID: {order['user_id']}"
                
                orders_text += f"""
• #{order['order_number']}
  👤 {user_name}
  💰 {format_price(order['total_amount'])}
  📊 {status}
  📅 {format_date(order['created_at'])}
  🔗 <code>order_detail_{order['id']}</code>
"""
            
            # Разделяем сообщение если слишком длинное
            messages = split_message(orders_text, 4000)
            
            for i, msg in enumerate(messages):
                if i == 0:
                    await query.edit_message_text(
                        msg,
                        parse_mode='HTML'
                    )
                else:
                    await context.bot.send_message(
                        chat_id=query.message.chat_id,
                        text=msg,
                        parse_mode='HTML'
                    )
            
            # Добавляем клавиатуру к последнему сообщению
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text="👇 Используйте кнопки для управления:",
                reply_markup=get_admin_orders_keyboard(),
                parse_mode='HTML'
            )
            
    except Exception as e:
        logger.error(f"Ошибка при получении заказов: {e}")
        await query.edit_message_text(
            "❌ Произошла ошибка при получении заказов.",
            reply_markup=get_admin_orders_keyboard()
        )

async def show_order_detail(update: Update, context: ContextTypes.DEFAULT_TYPE, order_id):
    """Показать детали заказа"""
    query = update.callback_query
    order = OrderModel.get_order_details(order_id)
    
    if not order:
        await query.edit_message_text(
            "❌ Заказ не найден.",
            reply_markup=get_admin_orders_keyboard()
        )
        return
    
    order_info = OrderModel.format_order_info(order)
    
    # Добавляем информацию о пользователе
    user_info = f"""
👤 <b>Информация о клиенте:</b>
Имя: {order.get('first_name', 'Не указано')}
Фамилия: {order.get('last_name', 'Не указано')}
Телефон: {order.get('phone', 'Не указано')}
"""
    
    # Кнопки для управления заказом
    keyboard = [
        [
            InlineKeyboardButton("✅ Подтвердить оплату", callback_data=f"admin_confirm_{order_id}"),
            InlineKeyboardButton("🚧 В работу", callback_data=f"admin_progress_{order_id}")
        ],
        [
            InlineKeyboardButton("🏁 Завершить", callback_data=f"admin_complete_{order_id}"),
            InlineKeyboardButton("❌ Отменить", callback_data=f"admin_cancel_{order_id}")
        ],
        [InlineKeyboardButton("↩️ Назад к заказам", callback_data="admin_orders")]
    ]
    
    await query.edit_message_text(
        f"{order_info}\n\n{user_info}",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='HTML'
    )

async def admin_order_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка действий с заказом в админке"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    if not UserModel.is_admin(user.id):
        return
    
    action_parts = query.data.split('_')
    action = action_parts[1]
    order_id = int(action_parts[2])
    
    status_map = {
        'confirm': 'paid',
        'progress': 'in_progress',
        'complete': 'completed',
        'cancel': 'cancelled'
    }
    
    new_status = status_map.get(action)
    if new_status:
        if OrderModel.update_status(order_id, new_status, user.id, f"Изменено администратором {user.id}"):
            await query.answer(f"✅ Статус обновлен на {OrderModel.get_status_text(new_status)}")
            
            # Получаем обновленную информацию
            order = OrderModel.get_order_details(order_id)
            order_info = OrderModel.format_order_info(order)
            
            keyboard = [
                [
                    InlineKeyboardButton("✅ Подтвердить оплату", callback_data=f"admin_confirm_{order_id}"),
                    InlineKeyboardButton("🚧 В работу", callback_data=f"admin_progress_{order_id}")
                ],
                [
                    InlineKeyboardButton("🏁 Завершить", callback_data=f"admin_complete_{order_id}"),
                    InlineKeyboardButton("❌ Отменить", callback_data=f"admin_cancel_{order_id}")
                ],
                [InlineKeyboardButton("↩️ Назад к заказам", callback_data="admin_orders")]
            ]
            
            await query.edit_message_text(
                f"✅ Статус обновлен!\n\n{order_info}",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
        else:
            await query.answer("❌ Ошибка при обновлении статуса")

async def show_admin_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать управление услугами"""
    query = update.callback_query
    await query.edit_message_text(
        "📋 <b>Управление услугами</b>\n\nВыберите действие:",
        reply_markup=get_admin_services_keyboard(),
        parse_mode='HTML'
    )

async def admin_panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка кнопки Админ через Callback"""
    query = update.callback_query
    await query.answer()
    await admin_panel(update, context)

# Регистрация обработчиков
admin_callbacks = [
    CallbackQueryHandler(admin_callback, pattern="^admin_"),
    CallbackQueryHandler(admin_order_action, pattern="^admin_(confirm|progress|complete|cancel)_"),
    CallbackQueryHandler(show_all_orders, pattern="^orders_all$"),
]