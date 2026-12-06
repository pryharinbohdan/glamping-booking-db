-- sql/crud_examples.sql
-- Приклади CRUD, транзакцій і перевірок обмежень. Зміни відкочуються ROLLBACK,
-- окрім створення демо-клієнта, який видаляється в кінці.
-- Запуск (з кореня репозиторію, після docker compose up):
--   docker compose exec -T postgres psql -U glamping_owner -d glamping_db < sql/crud_examples.sql

\echo '== 1. CREATE: демо-клієнт'
INSERT INTO users (role_id, email, password_hash, full_name, phone)
SELECT id, 'demo.client@example.com', 'demo-hash-not-for-login', 'Демо Клієнт', '+380500000001'
FROM roles WHERE name = 'client'
ON CONFLICT (email) DO NOTHING;

\echo '== 2. READ: вільні одиниці на 10-12 січня 2027 (правило доби 14:00-12:00 Europe/Kyiv)'
SELECT u.id, u.name, c.base_price_per_night,
       c.base_price_per_night * 2 AS total_2_nights
FROM units u
JOIN categories c ON c.id = u.category_id
WHERE u.is_active
  AND NOT EXISTS (
        SELECT 1 FROM bookings b
        WHERE b.unit_id = u.id
          AND b.stay_period && tstzrange(
                (DATE '2027-01-10' + TIME '14:00') AT TIME ZONE 'Europe/Kyiv',
                (DATE '2027-01-12' + TIME '12:00') AT TIME ZONE 'Europe/Kyiv', '[)')
          AND (b.status = 'confirmed' OR (b.status = 'hold' AND b.expires_at > now()))
  )
ORDER BY u.id;

\echo '== 3. CREATE + UPDATE у транзакції, потім ROLLBACK'
BEGIN;
INSERT INTO bookings (unit_id, user_id, check_in_date, check_out_date, stay_period, status, expires_at, total_amount)
SELECT 1, u.id, DATE '2027-01-10', DATE '2027-01-12',
       tstzrange((DATE '2027-01-10' + TIME '14:00') AT TIME ZONE 'Europe/Kyiv',
                 (DATE '2027-01-12' + TIME '12:00') AT TIME ZONE 'Europe/Kyiv', '[)'),
       'hold', now() + interval '15 minutes', 3600.00
FROM users u WHERE u.email = 'demo.client@example.com';
UPDATE bookings SET status = 'confirmed', expires_at = NULL
WHERE unit_id = 1 AND check_in_date = DATE '2027-01-10';
INSERT INTO booking_audit_logs (booking_id, changed_by_user_id, old_status, new_status, reason)
SELECT b.id, NULL, 'hold', 'confirmed', 'Демо: підтвердження оплати'
FROM bookings b WHERE b.unit_id = 1 AND b.check_in_date = DATE '2027-01-10';
SELECT b.id, b.status, COUNT(a.id) AS audit_rows
FROM bookings b LEFT JOIN booking_audit_logs a ON a.booking_id = b.id
WHERE b.unit_id = 1 AND b.check_in_date = DATE '2027-01-10'
GROUP BY b.id, b.status;
ROLLBACK;

\echo '== 4. EXCLUDE: другий hold на перетинні дати (очікувано ERROR 23P01 conflicting key)'
BEGIN;
INSERT INTO bookings (unit_id, user_id, check_in_date, check_out_date, stay_period, status, expires_at, total_amount)
SELECT 1, u.id, DATE '2027-01-10', DATE '2027-01-12',
       tstzrange((DATE '2027-01-10' + TIME '14:00') AT TIME ZONE 'Europe/Kyiv',
                 (DATE '2027-01-12' + TIME '12:00') AT TIME ZONE 'Europe/Kyiv', '[)'),
       'hold', now() + interval '15 minutes', 3600.00
FROM users u WHERE u.email = 'demo.client@example.com';
INSERT INTO bookings (unit_id, user_id, check_in_date, check_out_date, stay_period, status, expires_at, total_amount)
SELECT 1, u.id, DATE '2027-01-11', DATE '2027-01-13',
       tstzrange((DATE '2027-01-11' + TIME '14:00') AT TIME ZONE 'Europe/Kyiv',
                 (DATE '2027-01-13' + TIME '12:00') AT TIME ZONE 'Europe/Kyiv', '[)'),
       'hold', now() + interval '15 minutes', 3600.00
FROM users u WHERE u.email = 'demo.client@example.com';
ROLLBACK;

\echo '== 5. TRIGGER: недопустимий перехід expired -> confirmed (очікувано ERROR check_violation)'
BEGIN;
INSERT INTO bookings (unit_id, user_id, check_in_date, check_out_date, stay_period, status, expires_at, total_amount)
SELECT 2, u.id, DATE '2027-02-01', DATE '2027-02-03',
       tstzrange((DATE '2027-02-01' + TIME '14:00') AT TIME ZONE 'Europe/Kyiv',
                 (DATE '2027-02-03' + TIME '12:00') AT TIME ZONE 'Europe/Kyiv', '[)'),
       'expired', NULL, 3600.00
FROM users u WHERE u.email = 'demo.client@example.com';
UPDATE bookings SET status = 'confirmed'
WHERE unit_id = 2 AND check_in_date = DATE '2027-02-01';
ROLLBACK;

\echo '== 6. TRIGGER: допустимий перехід hold -> confirmed (очікувано UPDATE 1)'
BEGIN;
INSERT INTO bookings (unit_id, user_id, check_in_date, check_out_date, stay_period, status, expires_at, total_amount)
SELECT 3, u.id, DATE '2027-03-01', DATE '2027-03-03',
       tstzrange((DATE '2027-03-01' + TIME '14:00') AT TIME ZONE 'Europe/Kyiv',
                 (DATE '2027-03-03' + TIME '12:00') AT TIME ZONE 'Europe/Kyiv', '[)'),
       'hold', now() + interval '15 minutes', 3500.00
FROM users u WHERE u.email = 'demo.client@example.com';
UPDATE bookings SET status = 'confirmed', expires_at = NULL
WHERE unit_id = 3 AND check_in_date = DATE '2027-03-01';
ROLLBACK;

\echo '== 7. ПРАВА: DELETE журналу аудиту під роллю застосунку (очікувано ERROR permission denied)'
SET ROLE glamping_app;
DELETE FROM booking_audit_logs;
RESET ROLE;

\echo '== 8. CLEANUP: видалення демо-клієнта'
DELETE FROM users WHERE email = 'demo.client@example.com';
