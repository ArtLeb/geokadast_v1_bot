-- Обновление структуры базы данных для бота кадастрового инженера

-- 1. Добавляем поле для роли инженера в таблицу users
ALTER TABLE users 
ADD COLUMN is_engineer BOOLEAN DEFAULT FALSE AFTER is_admin;

-- 2. Обновляем существующих пользователей (админы также могут быть инженерами)
UPDATE users SET is_engineer = TRUE WHERE is_admin = TRUE;

-- 3. Добавляем поля для документов в таблицу services
ALTER TABLE services 
ADD COLUMN required_documents TEXT AFTER description,
ADD COLUMN duration VARCHAR(100) AFTER required_documents,
ADD COLUMN is_featured BOOLEAN DEFAULT FALSE AFTER is_active;

-- 4. Обновляем данные услуг с информацией о документах
UPDATE services SET 
    required_documents = 'Паспорт, СНИЛС, выписка из ЕГРН на земельный участок',
    duration = '3-7 рабочих дней'
WHERE service_id = 1;

UPDATE services SET 
    required_documents = 'Кадастровая выписка (не старше 1 месяца)',
    duration = '1-3 рабочих дня'
WHERE service_id = 2;

UPDATE services SET 
    required_documents = 'Паспорт, СНИЛС, электронная подпись (при наличии)',
    duration = '5-10 рабочих дней'
WHERE service_id = 3;

UPDATE services SET 
    required_documents = 'Техническое задание, правоустанавливающие документы',
    duration = '3-7 рабочих дней'
WHERE service_id = 4;

UPDATE services SET 
    required_documents = 'Паспорт, СНИЛС, выписка из ЕГРН',
    duration = '7-14 рабочих дней'
WHERE service_id = 5;

UPDATE services SET 
    required_documents = 'Паспорт, СНИЛС, выписка из ЕГРН, КПТ',
    duration = '5-10 рабочих дней'
WHERE service_id = 6;

UPDATE services SET 
    required_documents = 'Полный пакет документов для согласования',
    duration = '10-20 рабочих дней'
WHERE service_id = 7;

-- 5. Добавляем таблицу для отзывов (если еще не существует)
CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    user_id INT NOT NULL,
    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_verified BOOLEAN DEFAULT FALSE,
    verified_by INT NULL,
    verified_at DATETIME NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (verified_by) REFERENCES users(id) ON DELETE SET NULL
);

-- 6. Добавляем индекс для быстрого поиска отзывов
CREATE INDEX idx_reviews_order ON reviews(order_id);
CREATE INDEX idx_reviews_user ON reviews(user_id);
CREATE INDEX idx_reviews_rating ON reviews(rating);

-- 7. Добавляем поле для даты выезда в orders
ALTER TABLE orders 
ADD COLUMN appointment_date DATETIME NULL AFTER payment_phone,
ADD COLUMN engineer_id INT NULL AFTER appointment_date,
ADD COLUMN location_address TEXT NULL AFTER engineer_id,
ADD FOREIGN KEY (engineer_id) REFERENCES users(id) ON DELETE SET NULL;

-- 8. Создаем таблицу для временных данных заказа (если нужно)
CREATE TABLE IF NOT EXISTS order_temporary_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    service_id INT NULL,
    selected_date DATETIME NULL,
    engineer_id INT NULL,
    payment_method VARCHAR(50) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME DEFAULT (CURRENT_TIMESTAMP + INTERVAL 1 HOUR),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL,
    FOREIGN KEY (engineer_id) REFERENCES users(id) ON DELETE SET NULL
);

-- 9. Добавляем индексы для производительности
CREATE INDEX idx_orders_user_status ON orders(user_id, status);
CREATE INDEX idx_orders_created ON orders(created_at);
CREATE INDEX idx_services_active ON services(is_active);
CREATE INDEX idx_cart_user ON cart(user_id);
CREATE INDEX idx_notifications_user ON notifications(user_id, is_read);

-- 10. Добавляем триггер для автоматического обновления updated_at
DELIMITER //
CREATE TRIGGER update_order_updated_at
BEFORE UPDATE ON orders
FOR EACH ROW
BEGIN
    SET NEW.updated_at = CURRENT_TIMESTAMP;
END//
DELIMITER ;

-- 11. Создаем представление для статистики
CREATE OR REPLACE VIEW order_statistics AS
SELECT 
    DATE(created_at) as order_date,
    COUNT(*) as total_orders,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_orders,
    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_orders,
    SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) as paid_orders,
    SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled_orders,
    COALESCE(SUM(total_amount), 0) as daily_revenue
FROM orders
GROUP BY DATE(created_at)
ORDER BY order_date DESC;

-- 12. Добавляем поле для отслеживания источника заказа
ALTER TABLE orders 
ADD COLUMN source VARCHAR(50) DEFAULT 'telegram' AFTER status;

-- 13. Обновляем существующие заказы
UPDATE orders SET source = 'telegram' WHERE source IS NULL;

-- 14. Создаем таблицу для промо-акций (если нужно расширить функционал)
CREATE TABLE IF NOT EXISTS promotions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    discount_type ENUM('percentage', 'fixed') DEFAULT 'percentage',
    discount_value DECIMAL(10,2) NOT NULL,
    min_order_amount DECIMAL(10,2) DEFAULT 0,
    max_uses INT DEFAULT 1,
    used_count INT DEFAULT 0,
    valid_from DATETIME NULL,
    valid_until DATETIME NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 15. Добавляем базовые промо-коды
INSERT INTO promotions (code, description, discount_type, discount_value, min_order_amount, max_uses, valid_until) VALUES
('WELCOME10', 'Скидка 10% для новых клиентов', 'percentage', 10.00, 5000.00, 100, DATE_ADD(NOW(), INTERVAL 90 DAY)),
('FIRSTORDER', 'Фиксированная скидка 1000₽ на первый заказ', 'fixed', 1000.00, 10000.00, 1, DATE_ADD(NOW(), INTERVAL 180 DAY));

-- Вывод информации об обновлении
SELECT 'База данных успешно обновлена!' as message;