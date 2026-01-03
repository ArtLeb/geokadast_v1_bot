from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from models.user import UserModel
from models.service import ServiceModel
from models.order import OrderModel
from keyboards import *
from utils import *
from config import Config
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
SELECTING_SERVICE, SELECTING_DATE, SELECTING_ENGINEER, CONFIRMING_ORDER, PAYMENT = range(5)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /start"""
    user = update.effective_user
    
    # Сохраняем/обновляем пользователя в БД
    db_user = UserModel.get_or_create(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    if not db_user:
        await update.message.reply_text("❌ Произошла ошибка при регистрации. Попробуйте позже.")
        return
    
    # Сохраняем user_id в контексте
    context.user_data['user_id'] = db_user['id']
    
    welcome_text = f"""
👋 Добро пожаловать, {user.first_name}!

Я бот для заказа услуг кадастрового инженера.

🏠 <b>Главная</b> - возврат в главное меню
📋 <b>Услуги</b> - просмотр и заказ услуг
🛒 <b>Корзина</b> - ваши текущие заказы
👤 <b>Профиль</b> - ваши данные и история заказов
"""
    
    if UserModel.is_admin(user.id):
        welcome_text += "\n⚙️ <b>Админ</b> - панель администратора"
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=get_main_keyboard(user.id),
        parse_mode='HTML'
    )

async def show_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показ списка услуг"""
    services = ServiceModel.get_all()
    
    if not services:
        await update.message.reply_text(
            "📭 В данный момент услуги временно недоступны. Приносим извинения за неудобства."
        )
        return
    
    message = "📋 <b>Доступные услуги:</b>\n\n"
    for service in services:
        price = format_price(service['price'])
        message += f"• <b>{service['name']}</b> - {price}\n"
    
    message += "\n👇 Выберите услугу для получения подробной информации:"
    
    await update.message.reply_text(
        message,
        reply_markup=get_services_keyboard(services),
        parse_mode='HTML'
    )

async def service_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка выбора услуги"""
    query = update.callback_query
    await query.answer()
    
    service_id = int(query.data.split('_')[1])
    service = ServiceModel.get_by_id(service_id)
    
    if not service:
        await query.edit_message_text("❌ Услуга не найдена.")
        return
    
    # Сохраняем выбранную услугу в контексте
    context.user_data['selected_service'] = service
    
    # Показываем детали услуги
    service_info = ServiceModel.format_service_info(service)
    
    await query.edit_message_text(
        service_info,
        reply_markup=get_service_details_keyboard(service_id),
        parse_mode='HTML'
    )

async def select_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Выбор даты выезда"""
    query = update.callback_query
    await query.answer()
    
    service_id = int(query.data.split('_')[1])
    service = ServiceModel.get_by_id(service_id)
    
    if not service:
        await query.edit_message_text("❌ Услуга не найдена.")
        return
    
    # Показываем доступные даты (ближайшие 14 дней)
    dates_text = "📅 <b>Выберите дату выезда специалиста:</b>\n\n"
    
    available_dates = []
    today = datetime.now()
    
    for i in range(1, 15):
        date = today + timedelta(days=i)
        if date.weekday() < 5:  # Только рабочие дни
            date_str = date.strftime("%d.%m.%Y")
            available_dates.append(date_str)
            dates_text += f"{i}. {date_str}\n"
    
    context.user_data['available_dates'] = available_dates
    
    await query.edit_message_text(
        dates_text + "\n✏️ <b>Отправьте номер даты (1-14)</b>:",
        parse_mode='HTML'
    )
    
    return SELECTING_DATE

async def process_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка выбранной даты"""
    try:
        date_num = int(update.message.text)
        if 1 <= date_num <= len(context.user_data['available_dates']):
            selected_date = context.user_data['available_dates'][date_num - 1]
            context.user_data['selected_date'] = selected_date
            
            # Получаем список инженеров
            engineers = UserModel.get_engineers()
            
            if not engineers:
                await update.message.reply_text(
                    "❌ В данный момент нет доступных специалистов. Попробуйте позже."
                )
                return ConversationHandler.END
            
            engineers_text = "👨‍💼 <b>Выберите специалиста:</b>\n\n"
            
            await update.message.reply_text(
                f"✅ Дата выбрана: {selected_date}\n\n{engineers_text}",
                reply_markup=get_engineers_keyboard(engineers),
                parse_mode='HTML'
            )
            
            return SELECTING_ENGINEER
        else:
            await update.message.reply_text(
                "❌ Пожалуйста, выберите номер из списка (1-14)."
            )
            return SELECTING_DATE
    except ValueError:
        await update.message.reply_text(
            "❌ Пожалуйста, введите номер даты (цифру от 1 до 14)."
        )
        return SELECTING_DATE

async def select_engineer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Выбор инженера"""
    query = update.callback_query
    await query.answer()
    
    if query.data == 'back_to_services':
        await show_services_callback(update, context)
        return ConversationHandler.END
    
    try:
        engineer_id = int(query.data.split('_')[1])
        context.user_data['selected_engineer_id'] = engineer_id
        
        # Получаем информацию об услуге
        service = context.user_data.get('selected_service')
        if not service:
            await query.edit_message_text("❌ Информация об услуге утеряна.")
            return ConversationHandler.END
        
        service_info = ServiceModel.format_service_info(service)
        date = context.user_data.get('selected_date', 'не указана')
        
        confirmation_text = f"""
✅ <b>Подтверждение заказа</b>

{service_info}

📅 <b>Дата выезда:</b> {date}
👨‍💼 <b>Специалист:</b> выбран

💰 <b>Итого к оплате:</b> {format_price(service.get('price', 0))}

<b>Пожалуйста, подтвердите заказ:</b>
"""
        
        await query.edit_message_text(
            confirmation_text,
            reply_markup=get_order_confirmation_keyboard(),
            parse_mode='HTML'
        )
        
        return CONFIRMING_ORDER
    except (ValueError, IndexError) as e:
        logger.error(f"Ошибка при выборе инженера: {e}")
        await query.edit_message_text("❌ Произошла ошибка. Пожалуйста, начните заново.")
        return ConversationHandler.END

async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Подтверждение заказа"""
    query = update.callback_query
    await query.answer()
    
    if query.data == 'cancel_order':
        await query.edit_message_text("❌ Заказ отменен.")
        return ConversationHandler.END
    
    # Создаем заказ
    user_id = context.user_data.get('user_id')
    service = context.user_data.get('selected_service')
    
    if not user_id or not service:
        await query.edit_message_text("❌ Произошла ошибка. Пожалуйста, начните заново.")
        return ConversationHandler.END
    
    # Запрашиваем способ оплаты
    await query.edit_message_text(
        "💳 <b>Выберите способ оплаты:</b>",
        reply_markup=get_payment_keyboard(),
        parse_mode='HTML'
    )
    
    return PAYMENT

async def process_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка выбора способа оплаты"""
    query = update.callback_query
    await query.answer()
    
    if query.data == 'cancel_order':
        await query.edit_message_text("❌ Заказ отменен.")
        return ConversationHandler.END
    
    user_id = context.user_data.get('user_id')
    service = context.user_data.get('selected_service')
    engineer_id = context.user_data.get('selected_engineer_id')
    date = context.user_data.get('selected_date')
    
    # Проверяем наличие всех необходимых данных
    if not user_id or not service:
        await query.edit_message_text(
            "❌ Недостаточно данных для создания заказа. Пожалуйста, начните заново."
        )
        return ConversationHandler.END
    
    payment_method = 'cash' if query.data == 'payment_cash' else 'bank_transfer'
    payment_phone = Config.T_BANK_PHONE if payment_method == 'bank_transfer' else None
    
    # Создаем заказ
    order = OrderModel.create_order(
        user_id=user_id,
        service_id=service['id'],
        appointment_date=date,
        engineer_id=engineer_id,
        payment_method=payment_method,
        payment_phone=payment_phone
    )
    
    if order:
        order_info = OrderModel.format_order_info(order)
        
        if payment_method == 'bank_transfer':
            payment_text = f"""
✅ <b>Заказ #{order.get('order_number', 'N/A')} создан!</b>

📋 <b>Для завершения оформления:</b>
1. Совершите перевод на номер: <code>{Config.T_BANK_PHONE}</code>
2. Сумма: {format_price(order.get('total_amount', 0))}
3. В комментарии укажите: <b>Заказ #{order.get('order_number', 'N/A')}</b>

⏳ После проверки платежа заказ будет подтвержден.
            """
        else:
            payment_text = f"""
✅ <b>Заказ #{order.get('order_number', 'N/A')} создан!</b>

💵 Оплата наличными при выезде специалиста.
⏳ Ожидайте подтверждения заказа администратором.
            """
        
        await query.edit_message_text(
            payment_text + f"\n\n{order_info}",
            parse_mode='HTML'
        )
        
        # Отправляем уведомление администраторам
        if Config.ADMIN_IDS:
            for admin_id in Config.ADMIN_IDS:
                try:
                    await context.bot.send_message(
                        chat_id=admin_id,
                        text=f"🆕 <b>Новый заказ!</b>\n\n"
                             f"#{order.get('order_number', 'N/A')}\n"
                             f"Сумма: {format_price(order.get('total_amount', 0))}\n"
                             f"Способ оплаты: {'💵 Наличные' if payment_method == 'cash' else '🏦 Перевод'}\n"
                             f"Статус: {OrderModel.get_status_text(order.get('status', 'pending'))}",
                        parse_mode='HTML'
                    )
                except Exception as e:
                    logger.error(f"Ошибка отправки уведомления администратору {admin_id}: {e}")
    else:
        await query.edit_message_text(
            "❌ Произошла ошибка при создании заказа. Пожалуйста, попробуйте позже."
        )
    
    return ConversationHandler.END

async def show_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показ корзины/текущих заказов"""
    user_id = context.user_data.get('user_id')
    if not user_id:
        await update.message.reply_text("❌ Пожалуйста, начните с команды /start")
        return
    
    orders = OrderModel.get_user_orders(user_id, status_filter='pending')
    
    if not orders:
        await update.message.reply_text(
            "🛒 Ваша корзина пуста.\n\n📋 Перейдите в раздел 'Услуги' для оформления заказа."
        )
        return
    
    cart_text = "🛒 <b>Ваши текущие заказы:</b>\n\n"
    
    for order in orders:
        status = OrderModel.get_status_text(order['status'])
        cart_text += f"• #{order['order_number']} - {format_price(order['total_amount'])} - {status}\n"
    
    await update.message.reply_text(
        cart_text,
        reply_markup=get_cart_keyboard(orders),
        parse_mode='HTML'
    )

async def cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка действий с корзиной"""
    query = update.callback_query
    await query.answer()
    
    if query.data == 'clear_cart':
        user_id = context.user_data.get('user_id')
        if user_id:
            # Отменяем все pending заказы
            orders = OrderModel.get_user_orders(user_id, 'pending')
            for order in orders:
                OrderModel.update_status(order['id'], 'cancelled', user_id, "Очистка корзины")
            
            await query.edit_message_text(
                "🗑️ Все заказы в корзине отменены."
            )
        return
    
    elif query.data == 'main_menu':
        user = update.effective_user
        await query.edit_message_text(
            "🏠 Возврат в главное меню...",
            reply_markup=get_main_keyboard(user.id)
        )
    
    elif query.data == 'back_to_cart':
        await show_cart_callback(update, context)
    
    elif query.data == 'show_cart':
        await show_cart_callback(update, context)

async def order_detail_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка деталей заказа (order_ с ID)"""
    query = update.callback_query
    await query.answer()
    
    if query.data.startswith('order_'):
        try:
            # Извлекаем ID заказа (после "order_")
            order_id_str = query.data.split('_')[1]
            
            # Проверяем, что это число
            if order_id_str.isdigit():
                order_id = int(order_id_str)
                order = OrderModel.get_order_details(order_id)
                
                if order:
                    order_info = OrderModel.format_order_info(order)
                    await query.edit_message_text(
                        order_info,
                        reply_markup=get_order_actions_keyboard(order_id, order['status']),
                        parse_mode='HTML'
                    )
                else:
                    await query.edit_message_text("❌ Заказ не найден.")
            else:
                # Если не число, игнорируем (это может быть order_history)
                return
        except (ValueError, IndexError) as e:
            logger.error(f"Ошибка при обработке заказа: {e}")
            await query.edit_message_text("❌ Ошибка при обработке заказа.")

async def order_action_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка действий с заказом"""
    query = update.callback_query
    await query.answer()
    
    if query.data.startswith('pay_'):
        order_id = int(query.data.split('_')[1])
        order = OrderModel.get_order_details(order_id)
        
        if order:
            payment_text = f"""
💳 <b>Оплата заказа #{order['order_number']}</b>

📋 Для оплаты переведите {format_price(order['total_amount'])} на номер:
<code>{Config.T_BANK_PHONE}</code>

📝 В комментарии укажите: <b>Заказ #{order['order_number']}</b>

✅ После оплаты статус заказа будет обновлен.
            """
            
            await query.edit_message_text(
                payment_text,
                parse_mode='HTML'
            )
    
    elif query.data.startswith('cancel_'):
        order_id = int(query.data.split('_')[1])
        user_id = context.user_data.get('user_id')
        
        if OrderModel.update_status(order_id, 'cancelled', user_id, "Отменен пользователем"):
            await query.edit_message_text(
                f"✅ Заказ #{order_id} отменен."
            )
        else:
            await query.edit_message_text(
                "❌ Не удалось отменить заказ."
            )
    
    elif query.data.startswith('review_'):
        order_id = int(query.data.split('_')[1])
        context.user_data['review_order_id'] = order_id
        
        await query.edit_message_text(
            "📝 <b>Оставьте отзыв о выполненной работе:</b>\n\n"
            "Пожалуйста, напишите ваш отзыв и оценку от 1 до 5 звезд.\n"
            "Пример: 'Отличная работа! Быстро и качественно. 5'",
            parse_mode='HTML'
        )

async def show_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показ профиля пользователя"""
    user = update.effective_user
    user_id = context.user_data.get('user_id')
    
    if not user_id:
        db_user = UserModel.get_or_create(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )
        user_id = db_user['id'] if db_user else None
    
    if not user_id:
        await update.message.reply_text("❌ Произошла ошибка.")
        return
    
    # Получаем статистику пользователя
    stats = UserModel.get_user_stats(user_id)
    
    profile_text = f"""
👤 <b>Ваш профиль</b>

👤 Имя: {user.first_name or 'Не указано'}
📛 Фамилия: {user.last_name or 'Не указано'}
🔗 Username: @{user.username or 'Не указано'}
🆔 ID: {user.id}

📊 <b>Статистика:</b>
📦 Всего заказов: {stats['total_orders'] if stats else 0}
✅ Завершено: {stats['completed_orders'] if stats else 0}
⏳ В ожидании: {stats['pending_orders'] if stats else 0}
🚧 В работе: {stats['in_progress_orders'] if stats else 0}
❌ Отменено: {stats['cancelled_orders'] if stats else 0}
💰 Всего потрачено: {format_price(stats['total_spent']) if stats else '0₽'}
"""
    
    await update.message.reply_text(
        profile_text,
        reply_markup=get_profile_keyboard(),
        parse_mode='HTML'
    )

async def profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка действий в профиле"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    user_id = context.user_data.get('user_id')
    
    if not user_id:
        await query.edit_message_text("❌ Пожалуйста, начните с команды /start")
        return
    
    if query.data == 'order_history':
        await query.edit_message_text(
            "📋 <b>История заказов</b>\n\nВыберите фильтр для просмотра:",
            reply_markup=get_order_history_filter_keyboard(),
            parse_mode='HTML'
        )
    
    elif query.data.startswith('filter_'):
        filter_type = query.data.split('_')[1]
        
        # Преобразуем filter_type в статус для БД
        status_map = {
            'active': ['pending', 'in_progress', 'paid'],
            'completed': ['completed'],
            'in_progress': ['in_progress'],
            'cancelled': ['cancelled'],
            'all': None
        }
        
        statuses = status_map.get(filter_type, None)
        
        if filter_type == 'all':
            orders = OrderModel.get_user_orders(user_id, status_filter=None)
        elif filter_type == 'active':
            # Для активных получаем все заказы и фильтруем
            all_orders = OrderModel.get_user_orders(user_id, status_filter=None)
            orders = [o for o in all_orders if o['status'] in ['pending', 'in_progress', 'paid']]
        else:
            orders = OrderModel.get_user_orders(user_id, status_filter=filter_type)
        
        if not orders:
            filter_names = {
                'active': 'активных',
                'completed': 'завершенных',
                'in_progress': 'в работе',
                'cancelled': 'отмененных',
                'all': ''
            }
            await query.edit_message_text(
                f"📭 {filter_names.get(filter_type, '')} заказов не найдено."
            )
            return
        
        orders_text = f"📋 <b>История заказов</b>\n\n"
        
        for order in orders:
            status = OrderModel.get_status_text(order['status'])
            created = format_date(order['created_at'])
            
            # Безопасное получение номера заказа
            order_number = order.get('order_number', f"ID: {order.get('id', 'N/A')}")
            
            orders_text += f"• <b>#{order_number}</b>\n"
            orders_text += f"  💰 {format_price(order['total_amount'])}\n"
            orders_text += f"  📊 {status}\n"
            orders_text += f"  📅 {created}\n\n"
        
        await query.edit_message_text(
            orders_text,
            reply_markup=get_order_history_filter_keyboard(),
            parse_mode='HTML'
        )
    
    elif query.data == 'back_to_profile':
        await show_profile_callback(update, context)
    
    elif query.data == 'statistics':
        stats = UserModel.get_user_stats(user_id)
        
        stats_text = f"""
📊 <b>Ваша статистика</b>

📦 Всего заказов: {stats['total_orders'] if stats else 0}
✅ Завершено: {stats['completed_orders'] if stats else 0}
⏳ В ожидании: {stats['pending_orders'] if stats else 0}
🚧 В работе: {stats['in_progress_orders'] if stats else 0}
❌ Отменено: {stats['cancelled_orders'] if stats else 0}
💰 Всего потрачено: {format_price(stats['total_spent']) if stats else '0₽'}

📈 <b>Активность:</b>
Последняя активность: только что
        """
        
        await query.edit_message_text(
            stats_text,
            reply_markup=get_profile_keyboard(),
            parse_mode='HTML'
        )
    
    elif query.data == 'edit_profile':
        await query.edit_message_text(
            "✏️ <b>Редактирование профиля</b>\n\n"
            "Функция редактирования профиля будет доступна в следующем обновлении.",
            parse_mode='HTML'
        )
    
    elif query.data == 'support':
        await query.edit_message_text(
            "📞 <b>Связь с поддержкой</b>\n\n"
            "По вопросам работы бота обращайтесь:\n"
            f"📱 Телефон: <code>{Config.T_BANK_PHONE}</code>\n"
            "⏰ Время работы: Пн-Пт с 9:00 до 18:00",
            parse_mode='HTML'
        )

async def show_services_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка кнопки Услуги через Callback"""
    query = update.callback_query
    await query.answer()
    await show_services(update, context)

async def show_cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка кнопки Корзина через Callback"""
    query = update.callback_query
    await query.answer()
    await show_cart(update, context)

async def show_profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка кнопки Профиль через Callback"""
    query = update.callback_query
    await query.answer()
    await show_profile(update, context)

# Создаем ConversationHandler для заказа услуг
order_conversation = ConversationHandler(
    entry_points=[CallbackQueryHandler(select_date, pattern="^date_")],
    states={
        SELECTING_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_date)],
        SELECTING_ENGINEER: [CallbackQueryHandler(select_engineer, pattern="^(engineer_|back_to_services)")],
        CONFIRMING_ORDER: [CallbackQueryHandler(confirm_order, pattern="^(confirm_order|cancel_order)")],
        PAYMENT: [CallbackQueryHandler(process_payment, pattern="^(payment_|cancel_order)")]
    },
    fallbacks=[CommandHandler("cancel", lambda u,c: ConversationHandler.END)],
    allow_reentry=True
)