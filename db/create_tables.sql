-- db/create_tables.sql – СТРУКТУРА бази my_app.db: 3 таблиці, 2 зв'язки.
-- clients 1 ──< sales >── 1 products
-- (один клієнт – багато рядків продажів; один товар – багато рядків продажів)

CREATE TABLE clients (
    client_id    TEXT    PRIMARY KEY,                     -- C01, C02, ...
    name         TEXT    NOT NULL,
    city         TEXT    NOT NULL,
    segment      TEXT    NOT NULL,                        -- магазин / будмаркет / садовий центр
    overdue_days INTEGER NOT NULL DEFAULT 0 CHECK (overdue_days >= 0)
);

CREATE TABLE products (
    code     TEXT    PRIMARY KEY,                         -- KV-1001, ...
    name     TEXT    NOT NULL UNIQUE,
    category TEXT    NOT NULL,
    price    REAL    NOT NULL CHECK (price > 0),          -- ціна за каталогом, грн
    pack_qty INTEGER NOT NULL DEFAULT 1 CHECK (pack_qty > 0)
);

CREATE TABLE sales (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,          -- номер рядка продажу
    order_id  TEXT    NOT NULL,                           -- одне замовлення = кілька рядків
    date      TEXT    NOT NULL,                           -- 'РРРР-ММ-ДД'
    client_id TEXT    NOT NULL,
    code      TEXT    NOT NULL,
    qty       INTEGER NOT NULL CHECK (qty > 0),
    price     REAL    NOT NULL CHECK (price > 0),         -- ціна в цьому замовленні (зі знижкою)
    FOREIGN KEY (client_id) REFERENCES clients (client_id),
    FOREIGN KEY (code)      REFERENCES products (code)
);

-- ДЗ8: нотатки після візиту. Їх створює, змінює й видаляє API (api.py).
CREATE TABLE IF NOT EXISTS notes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id TEXT    NOT NULL,
    date      TEXT    NOT NULL,                           -- 'РРРР-ММ-ДД', коли записали
    text      TEXT    NOT NULL CHECK (length(text) BETWEEN 1 AND 500),
    done      INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1)),   -- 1 = обіцянку виконано
    FOREIGN KEY (client_id) REFERENCES clients (client_id)
);
