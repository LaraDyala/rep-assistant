"""Будує базу db/my_app.db з CSV-файлів проєкту.

1. Створює таблиці за описом у db/create_tables.sql.
2. Переносить дані: clients, products, sales.
   Погані рядки продажів не потрапляють у базу: їх відсіює load_sales, як і в застосунку.

Запуск з кореня проєкту:  python -m tools.build_db
Перед запуском закрийте базу в DB Browser, інакше Windows не дасть її перезаписати.
"""
import sqlite3

from app import config
from app.data_loader import load_all

SCHEMA_FILE = config.BASE_DIR / "db" / "create_tables.sql"


def main():
    sales, warnings, products, clients = load_all(
        config.SALES_FILE, config.PRODUCTS_FILE, config.CLIENTS_FILE
    )
    sales = sales.copy()
    sales["date"] = sales["date"].dt.strftime("%Y-%m-%d")   # у SQLite дата – це текст

    config.DB_FILE.unlink(missing_ok=True)                   # щоразу будуємо з нуля
    conn = sqlite3.connect(config.DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")                 # SQLite перевірятиме зв'язки
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

    clients.to_sql("clients", conn, if_exists="append", index=False)
    products.to_sql("products", conn, if_exists="append", index=False)
    sales.to_sql("sales", conn, if_exists="append", index=False)
    conn.commit()
    conn.close()

    print(f"Готово: {config.DB_FILE}")
    print(f"clients: {len(clients)}, products: {len(products)}, sales: {len(sales)}")
    print(f"Пропущено поганих рядків: {len(warnings)}")


if __name__ == "__main__":
    main()
