# main.py – ПОКАЗ у терміналі: бриф перед візитом для кількох клієнтів.
# Запуск з кореня проєкту:  python main.py
from dbm import error

from app import config
from app.brief import filter_sales, make_brief, summarize
from app.data_loader import load_all
from app.exceptions import ReportError

CLIENTS_TO_SHOW = ["C07", "C03", "C08", "C10", "C99"]   # C99 – навмисно неіснуючий


def print_brief(client_id, sales, products, clients, today):
    """Друкує бриф одного клієнта: назва, обіг за 3 міс., до 3 рядків брифу."""
    found = clients[clients["client_id"] == client_id]
    if found.empty:
        print(f"\nКлієнта {client_id} не знайдено")
        return

    client = found.iloc[0]
    client_sales = sales[sales["client_id"] == client_id]
    stats = summarize(filter_sales(sales, client_id, 3, today))

    print(f"\n{client['name']} ({client['city']})")
    print(f"   За 3 міс.: {stats['turnover']} грн, замовлень: {stats['orders']}")
    for line in make_brief(client["overdue_days"], client_sales, products, today):
        print("  ", line)


def main():
    try:
        sales, warnings, products, clients = load_all(
            config.SALES_FILE, config.PRODUCTS_FILE, config.CLIENTS_FILE
        )
    except ReportError as error:
        print("ПОМИЛКА:", error)
        return

    for w in warnings:
        print("УВАГА:", w)

    today = sales["date"].max()   # дані вигадані, тому «сьогодні» = дата останнього продажу
    for client_id in CLIENTS_TO_SHOW:
        print_brief(client_id, sales, products, clients, today)


if __name__ == "__main__":
    main()