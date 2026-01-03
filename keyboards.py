from telegram import (
    ReplyKeyboardMarkup, 
    InlineKeyboardMarkup, 
    InlineKeyboardButton,
    KeyboardButton
)
from config import Config

def get_main_keyboard(user_id=None):
    """Основная клавиатура с учетом роли пользователя"""
    is_admin = user_id in Config.ADMIN_IDS
    
    buttons = [
        [KeyboardButton("🏠 Главная"), KeyboardButton("📋 Услуги"), KeyboardButton("🛒 Корзина")],
        [KeyboardButton("👤 Профиль")]
    ]
    
    if is_admin:
        buttons[1].append(KeyboardButton("⚙️ Админ"))
    
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True, one_time_keyboard=False)

def get_services_keyboard(services):
    """Клавиатура с услугами"""
    keyboard = []
    for service in services:
        keyboard.append([
            InlineKeyboardButton(
                f"{service['name']} - {service['price']}₽",
                callback_data=f"service_{service['id']}"
            )
        ])
    return InlineKeyboardMarkup(keyboard)

def get_service_details_keyboard(service_id):
    """Клавиатура для деталей услуги"""
    keyboard = [
        [
            InlineKeyboardButton("📅 Выбрать дату", callback_data=f"date_{service_id}"),
            InlineKeyboardButton("❌ Отмена", callback_data="cancel")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_engineers_keyboard(engineers):
    """Клавиатура для выбора инженера"""
    keyboard = []
    for engineer in engineers:
        name = f"{engineer.get('first_name', '')} {engineer.get('last_name', '')}".strip()
        if not name:
            name = engineer.get('username', f"Инженер #{engineer['id']}")
        
        keyboard.append([
            InlineKeyboardButton(
                name,
                callback_data=f"engineer_{engineer['id']}"
            )
        ])
    keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data="back_to_services")])
    return InlineKeyboardMarkup(keyboard)

def get_payment_keyboard():
    """Клавиатура для выбора способа оплаты"""
    keyboard = [
        [
            InlineKeyboardButton("💵 Наличные по факту", callback_data="payment_cash"),
            InlineKeyboardButton("🏦 Перевод", callback_data="payment_transfer")
        ],
        [InlineKeyboardButton("❌ Отменить заказ", callback_data="cancel_order")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_order_confirmation_keyboard():
    """Клавиатура для подтверждения заказа"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Подтвердить", callback_data="confirm_order"),
            InlineKeyboardButton("❌ Отменить", callback_data="cancel_order")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_cart_keyboard(orders):
    """Клавиатура для корзины"""
    keyboard = []
    for order in orders:
        status_emoji = {
            'pending': '⏳',
            'paid': '✅',
            'in_progress': '🚧',
            'completed': '🏁',
            'cancelled': '❌'
        }.get(order['status'], '❓')
        
        keyboard.append([
            InlineKeyboardButton(
                f"{status_emoji} Заказ #{order['order_number']} - {order['total_amount']}₽",
                callback_data=f"order_{order['id']}"
            )
        ])
    keyboard.append([InlineKeyboardButton("🗑️ Очистить корзину", callback_data="clear_cart")])
    keyboard.append([InlineKeyboardButton("🏠 На главную", callback_data="main_menu")])
    return InlineKeyboardMarkup(keyboard)

def get_order_actions_keyboard(order_id, status):
    """Клавиатура действий с заказом"""
    keyboard = []
    
    if status == 'pending':
        keyboard.append([
            InlineKeyboardButton("💳 Оплатить", callback_data=f"pay_{order_id}"),
            InlineKeyboardButton("❌ Отменить", callback_data=f"cancel_{order_id}")
        ])
    elif status == 'paid':
        keyboard.append([
            InlineKeyboardButton("📝 Оставить отзыв", callback_data=f"review_{order_id}")
        ])
    
    keyboard.append([
        InlineKeyboardButton("↩️ Назад", callback_data="back_to_cart")
    ])
    
    return InlineKeyboardMarkup(keyboard)

def get_profile_keyboard():
    """Клавиатура профиля"""
    keyboard = [
        [
            InlineKeyboardButton("📋 История заказов", callback_data="order_history"),
            InlineKeyboardButton("📊 Статистика", callback_data="statistics")
        ],
        [
            InlineKeyboardButton("✏️ Редактировать профиль", callback_data="edit_profile"),
            InlineKeyboardButton("📞 Связаться с поддержкой", callback_data="support")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_order_history_filter_keyboard():
    """Клавиатура фильтров истории заказов"""
    keyboard = [
        [
            InlineKeyboardButton("⏳ Активные", callback_data="filter_active"),
            InlineKeyboardButton("✅ Завершенные", callback_data="filter_completed")
        ],
        [
            InlineKeyboardButton("🚧 В работе", callback_data="filter_in_progress"),
            InlineKeyboardButton("❌ Отмененные", callback_data="filter_cancelled")
        ],
        [
            InlineKeyboardButton("📋 Все заказы", callback_data="filter_all"),
            InlineKeyboardButton("↩️ Назад", callback_data="back_to_profile")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_keyboard():
    """Клавиатура администратора"""
    keyboard = [
        [
            InlineKeyboardButton("📊 Статистика", callback_data="admin_stats"),
            InlineKeyboardButton("📦 Заказы", callback_data="admin_orders")
        ],
        [
            InlineKeyboardButton("📋 Услуги", callback_data="admin_services"),
            InlineKeyboardButton("👥 Пользователи", callback_data="admin_users")
        ],
        [
            InlineKeyboardButton("🔔 Уведомления", callback_data="admin_notifications"),
            InlineKeyboardButton("📈 Аналитика", callback_data="admin_analytics")
        ],
        [InlineKeyboardButton("🏠 На главную", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_services_keyboard():
    """Клавиатура управления услугами"""
    keyboard = [
        [
            InlineKeyboardButton("➕ Добавить услугу", callback_data="add_service"),
            InlineKeyboardButton("✏️ Редактировать", callback_data="edit_services")
        ],
        [
            InlineKeyboardButton("🗑️ Удалить услугу", callback_data="delete_service"),
            InlineKeyboardButton("📋 Список услуг", callback_data="list_services")
        ],
        [InlineKeyboardButton("↩️ Назад", callback_data="back_to_admin")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_orders_keyboard():
    """Клавиатура управления заказами"""
    keyboard = [
        [
            InlineKeyboardButton("⏳ Ожидающие", callback_data="orders_pending"),
            InlineKeyboardButton("✅ Оплаченные", callback_data="orders_paid")
        ],
        [
            InlineKeyboardButton("🚧 В работе", callback_data="orders_in_progress"),
            InlineKeyboardButton("🏁 Завершенные", callback_data="orders_completed")
        ],
        [
            InlineKeyboardButton("📊 Все заказы", callback_data="orders_all"),
            InlineKeyboardButton("🔍 Поиск заказа", callback_data="search_order")
        ],
        [InlineKeyboardButton("↩️ Назад", callback_data="back_to_admin")]
    ]
    return InlineKeyboardMarkup(keyboard)