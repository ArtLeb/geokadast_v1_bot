#!/usr/bin/env python3
import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from config import Config
from handlers.user_handlers import *
from handlers.admin_handlers import *

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    """Запуск бота"""
    # Создаем приложение
    application = Application.builder().token(Config.BOT_TOKEN).build()
    
    # Обработчики команд
    application.add_handler(CommandHandler("start", start))
    
    # Обработчики текстовых сообщений
    application.add_handler(MessageHandler(filters.Text("🏠 Главная"), start))
    application.add_handler(MessageHandler(filters.Text("📋 Услуги"), show_services))
    application.add_handler(MessageHandler(filters.Text("🛒 Корзина"), show_cart))
    application.add_handler(MessageHandler(filters.Text("👤 Профиль"), show_profile))
    application.add_handler(MessageHandler(filters.Text("⚙️ Админ"), admin_panel))
    
    # Обработчики callback'ов пользователя
    application.add_handler(CallbackQueryHandler(service_callback, pattern="^service_"))
    application.add_handler(CallbackQueryHandler(cart_callback, pattern="^(clear_cart|main_menu|back_to_cart|show_cart)$"))
    application.add_handler(CallbackQueryHandler(order_action_callback, pattern="^(pay_|cancel_|review_)"))
    application.add_handler(CallbackQueryHandler(profile_callback, pattern="^(order_history|filter_|back_to_profile|statistics|edit_profile|support|show_profile|back_to_services)$"))
    
    # Обработчик для order_ с ID (должен быть после остальных)
    application.add_handler(CallbackQueryHandler(order_detail_callback, pattern="^order_"))
    
    # ConversationHandler для заказа услуг
    application.add_handler(order_conversation)
    
    # Обработчики админки
    for handler in admin_callbacks:
        application.add_handler(handler)
    
    # Добавляем обработчик для деталей заказа в админке
    application.add_handler(CallbackQueryHandler(lambda u,c: show_order_detail(u, c, int(u.callback_query.data.split('_')[2])), pattern="^order_detail_"))
    
    # Обработчик неизвестных команд
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, 
                                         lambda u,c: u.message.reply_text("🤔 Используйте кнопки меню для навигации.")))
    
    # Запуск бота
    logger.info("Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()