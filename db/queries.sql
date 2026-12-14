-- db/queries.sql – 7 запитів до my_app.db: питання торгового представника мовою SQL.
-- Виконувати: python -m tools.run_sql (усі) або python -m tools.run_sql 3 (лише №3).
-- «Сьогодні» в даних = 2026-11-25 (дата останнього продажу).


-- ===== SELECT з WHERE / ORDER BY / LIMIT =====

-- 1. Кому НЕ можна відвантажувати без оплати? Клієнти з простроченою оплатою, найбільша прострочка першою.
-- Результат: 4 клієнти. Першим C07 Будмаркет «Схід» – 47 дн., останнім C13 Затишна хата – 3 дн.
SELECT client_id, name, overdue_days
FROM clients
WHERE overdue_days > 0
ORDER BY overdue_days DESC;

-- 2. П'ять найдорожчих товарів каталогу (що пропонувати великим клієнтам).
-- Результат: першим KV-4002 Перфоратор 800 Вт – 5600 грн, п'ятим KV-2030 Лазерний далекомір 40 м – 1890 грн.
SELECT code, name, price
FROM products
ORDER BY price DESC
LIMIT 5;

-- 3. Що Господар (C03) купував востаннє? 5 останніх рядків продажів.
-- Результат: усі 5 рядків з одного замовлення Z-0346 від 2026-09-27 (першим KV-5001, 25 шт.) –
--            після нього Господар нічого не замовляв.
SELECT date, order_id, code, qty
FROM sales
WHERE client_id = 'C03'
ORDER BY date DESC, id DESC   -- id: у межах однієї дати порядок завжди однаковий
LIMIT 5;


-- ===== JOIN =====

-- 4. INNER JOIN: останні покупки Господаря з НАЗВАМИ товарів (у sales є лише код).
-- Результат: 6 рядків від 2026-09-27, напр. «Дриль-шуруповерт 18 В», 1 шт., 4200 грн.
--            Назви товарів з'явилися завдяки JOIN з products.
SELECT s.date, p.name, s.qty, s.price
FROM sales AS s
INNER JOIN products AS p ON s.code = p.code
WHERE s.client_id = 'C03' AND s.date >= '2026-09-01';

-- 5. LEFT JOIN, пошук «без пари»: які товари клієнт «Майстер» (C02) НІКОЛИ не купував?
--    Умова про клієнта стоїть в ON, а не в WHERE: так у результаті лишаються товари без продажів.
-- Результат: 7 товарів: Рівень 60 см і Рівень 120 см (Вимірювання) + 5 садових товарів.
--            Рівні – підказка для візиту: Майстер бере рулетки, а рівні ні.
SELECT p.code, p.name, p.category
FROM products AS p
LEFT JOIN sales AS s ON s.code = p.code AND s.client_id = 'C02'
WHERE s.id IS NULL;


-- ===== GROUP BY і HAVING =====

-- 6. Обіг і кількість замовлень по категоріях за рік – що продається найкраще.
-- Результат: 7 категорій. Найбільший обіг – Електроінструмент, 3 279 685 грн (249 замовлень),
--            найменший – Сад, 212 503 грн (93 замовлення).
SELECT p.category,
       ROUND(SUM(s.qty * s.price)) AS turnover,
       COUNT(DISTINCT s.order_id) AS orders
FROM sales AS s
INNER JOIN products AS p ON s.code = p.code
GROUP BY p.category
ORDER BY turnover DESC;

-- 7. HAVING: хто з клієнтів «згасає» – останнє замовлення понад 45 днів тому?
--    Межу рахує сам SQL: дата останнього продажу в базі мінус 45 днів (= 2026-10-11).
--    WHERE фільтрує рядки ДО групування, HAVING – групи ПІСЛЯ.
-- Результат: 1 клієнт – C03 Господар, останнє замовлення 2026-09-27.
--            Той самий «клієнт згасає», що знаходить бриф у Python.
SELECT c.client_id, c.name, MAX(s.date) AS last_order
FROM clients AS c
INNER JOIN sales AS s ON s.client_id = c.client_id
GROUP BY c.client_id, c.name
HAVING MAX(s.date) < date((SELECT MAX(date) FROM sales), '-45 days');
