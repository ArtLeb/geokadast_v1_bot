import mysql.connector
from config import Config
import sys

def execute_sql_file(filename):
    """Выполнить SQL файл"""
    try:
        # Читаем SQL файл
        with open(filename, 'r', encoding='utf-8') as file:
            sql_script = file.read()
        
        # Разделяем на отдельные команды
        sql_commands = sql_script.split(';')
        
        # Подключаемся к БД
        connection = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            port=Config.DB_PORT
        )
        
        cursor = connection.cursor()
        
        # Выполняем каждую команду
        for command in sql_commands:
            if command.strip():
                try:
                    cursor.execute(command)
                    print(f"✅ Выполнено: {command[:50]}...")
                except Exception as e:
                    print(f"⚠️ Ошибка в команде: {e}")
                    print(f"Команда: {command[:100]}")
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("\n✅ Обновление базы данных успешно завершено!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при выполнении SQL скрипта: {e}")
        return False

if __name__ == "__main__":
    print("🔄 Обновление структуры базы данных...")
    success = execute_sql_file('sql/update_db.sql')
    if success:
        sys.exit(0)
    else:
        sys.exit(1)