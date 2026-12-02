"""Генерує ВИГАДАНІ дані для застосунку: товари, клієнти, продажі за 12 місяців.

Запуск з кореня проєкту:  python tools/generate_data.py
Однаковий seed -> щоразу однакові файли.

У дані навмисно закладено «історії», які має знайти бриф:
  C03 «Господар»          – клієнт згасає: з серпня замовляє рідше й менше
  C05 «Сад і город»       – садовий центр: сильна весна, слабка зима
  C07 «Будмаркет Схід»    – прострочена оплата 47 днів
  C02 «Майстер»           – бере рулетки, але ніколи рівні (інші беруть разом)
  C08 «Все для дому»      – з липня перестав купувати свердла і біти
  C10 «Мегабуд»           – росте
  C14 «Дачник»            – новий клієнт з вересня
Плюс 3 зіпсовані рядки в кінці sales.csv – для перевірки обробки помилок.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# code, name, category, price (грн), pack_qty
PRODUCTS = [
    ("KV-1001", "Молоток 500 г", "Ручний інструмент", 320, 1),
    ("KV-1002", "Молоток 800 г", "Ручний інструмент", 410, 1),
    ("KV-1010", "Викрутка PH2", "Ручний інструмент", 95, 5),
    ("KV-1011", "Набір викруток 6 шт", "Ручний інструмент", 390, 1),
    ("KV-1020", "Плоскогубці 180 мм", "Ручний інструмент", 275, 1),
    ("KV-1021", "Кусачки бокові 160 мм", "Ручний інструмент", 290, 1),
    ("KV-1030", "Ключ розвідний 250 мм", "Ручний інструмент", 385, 1),
    ("KV-1031", "Набір ключів 8–19 мм", "Ручний інструмент", 890, 1),
    ("KV-2001", "Рулетка 5 м", "Вимірювання", 249, 1),
    ("KV-2002", "Рулетка 8 м", "Вимірювання", 349, 1),
    ("KV-2010", "Рівень 60 см", "Вимірювання", 410, 1),
    ("KV-2011", "Рівень 120 см", "Вимірювання", 650, 1),
    ("KV-2020", "Кутник 300 мм", "Вимірювання", 220, 1),
    ("KV-2030", "Лазерний далекомір 40 м", "Вимірювання", 1890, 1),
    ("KV-3001", "Набір свердел по металу 10 шт", "Свердла і біти", 450, 1),
    ("KV-3002", "Набір свердел по бетону 5 шт", "Свердла і біти", 380, 1),
    ("KV-3010", "Набір біт 32 шт", "Свердла і біти", 290, 1),
    ("KV-3011", "Свердло по бетону 8 мм", "Свердла і біти", 65, 10),
    ("KV-3020", "Коронка по дереву 68 мм", "Свердла і біти", 190, 1),
    ("KV-4001", "Дриль-шуруповерт 18 В", "Електроінструмент", 4200, 1),
    ("KV-4002", "Перфоратор 800 Вт", "Електроінструмент", 5600, 1),
    ("KV-4003", "Болгарка 125 мм", "Електроінструмент", 3100, 1),
    ("KV-4004", "Лобзик 650 Вт", "Електроінструмент", 2800, 1),
    ("KV-4010", "Акумулятор 18 В 2 Аг", "Електроінструмент", 1450, 1),
    ("KV-5001", "Диск відрізний 125 мм", "Абразиви", 32, 25),
    ("KV-5002", "Диск шліфувальний 125 мм", "Абразиви", 55, 10),
    ("KV-5003", "Шліфпапір P120", "Абразиви", 12, 50),
    ("KV-6001", "Секатор", "Сад", 350, 1),
    ("KV-6002", "Граблі", "Сад", 280, 1),
    ("KV-6003", "Лопата штикова", "Сад", 420, 1),
    ("KV-6004", "Шланг 20 м", "Сад", 790, 1),
    ("KV-6005", "Розпилювач", "Сад", 150, 5),
    ("KV-6006", "Сапка", "Сад", 240, 1),
    ("KV-7001", "Саморізи 3.5x35, уп. 200", "Кріплення", 85, 10),
    ("KV-7002", "Дюбелі 6 мм, уп. 100", "Кріплення", 60, 10),
    ("KV-7003", "Анкер 10 мм, уп. 20", "Кріплення", 110, 5),
]

# client_id, name, city, segment, overdue_days
CLIENTS = [
    ("C01", "Будцентр «Цегла»", "Львів", "будмаркет", 0),
    ("C02", "Магазин «Майстер»", "Рівне", "магазин", 0),
    ("C03", "Господар", "Луцьк", "магазин", 0),
    ("C04", "Інструмент-Дім", "Тернопіль", "магазин", 5),
    ("C05", "Сад і город", "Вінниця", "садовий центр", 0),
    ("C06", "Ремонт за годину", "Житомир", "магазин", 0),
    ("C07", "Будмаркет «Схід»", "Хмельницький", "будмаркет", 47),
    ("C08", "Все для дому", "Івано-Франківськ", "магазин", 0),
    ("C09", "Фермер", "Чернівці", "садовий центр", 12),
    ("C10", "Мегабуд", "Київ", "будмаркет", 0),
    ("C11", "Цвях", "Ужгород", "магазин", 0),
    ("C12", "Профі-Інструмент", "Полтава", "магазин", 0),
    ("C13", "Затишна хата", "Черкаси", "магазин", 3),
    ("C14", "Дачник", "Біла Церква", "садовий центр", 0),
    ("C15", "ТехноБуд", "Одеса", "будмаркет", 0),
]

START = date(2025, 12, 1)
END = date(2026, 11, 25)
PRICE = {p[0]: p[3] for p in PRODUCTS}
PACK = {p[0]: p[4] for p in PRODUCTS}
CATEGORY = {p[0]: p[2] for p in PRODUCTS}
SPRING = {3, 4, 5, 6, 7, 8}


def months():
    d = START
    while d <= END:
        yield d
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def orders_in_month(client_id, segment, month):
    """Скільки замовлень клієнт робить цього місяця – тут закладені «історії»."""
    base = {"будмаркет": 4, "магазин": 2, "садовий центр": 2}[segment]
    if client_id == "C03" and month >= date(2026, 8, 1):      # згасає
        base = {8: 1, 9: 1, 10: 0, 11: 0}[month.month]
    if segment == "садовий центр":                              # сезонність
        base = base + 2 if month.month in SPRING else max(base - 1, 1)
    if client_id == "C10":                                      # росте
        base = 2 + (month - START).days // 60
    if client_id == "C14" and month < date(2026, 9, 1):         # новий клієнт
        base = 0
    return base


def pick_lines(client_id, segment, month):
    """Які товари потрапляють в одне замовлення."""
    codes = [p[0] for p in PRODUCTS]
    if segment == "садовий центр":
        weights = [6 if CATEGORY[c] == "Сад" else 1 for c in codes]
    else:
        weights = [0.3 if CATEGORY[c] == "Сад" else 2 for c in codes]
    if month.month not in SPRING:
        weights = [w * 0.1 if CATEGORY[c] == "Сад" else w for c, w in zip(codes, weights)]
    if client_id == "C08" and month >= date(2026, 7, 1):        # перестав брати свердла
        weights = [0 if CATEGORY[c] == "Свердла і біти" else w for c, w in zip(codes, weights)]
    if client_id == "C02":                                      # ніколи не бере рівні
        weights = [0 if c in ("KV-2010", "KV-2011") else w for c, w in zip(codes, weights)]
    if client_id == "C08" and month < date(2026, 7, 1):         # раніше брав свердла часто
        weights = [w * 4 if CATEGORY[c] == "Свердла і біти" else w for c, w in zip(codes, weights)]

    n = random.randint(3, 7)
    chosen = set(random.choices(codes, weights=weights, k=n))
    # рулетку часто беруть разом з рівнем (крім C02)
    if "KV-2001" in chosen and client_id != "C02" and random.random() < 0.7:
        chosen.add("KV-2010")
    return sorted(chosen)


def main():
    DATA_DIR.mkdir(exist_ok=True)

    with open(DATA_DIR / "products.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["code", "name", "category", "price", "pack_qty"])
        w.writerows(PRODUCTS)

    with open(DATA_DIR / "clients.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["client_id", "name", "city", "segment", "overdue_days"])
        w.writerows(CLIENTS)

    rows = []
    order_no = 0
    for month in months():
        days_in_month = 28
        for client_id, _, _, segment, _ in CLIENTS:
            discount = 0.05 if segment == "будмаркет" else 0.0
            for _ in range(orders_in_month(client_id, segment, month)):
                day = month + timedelta(days=random.randint(0, days_in_month - 1))
                if day > END:
                    continue
                order_no += 1
                order_id = f"Z-{order_no:04d}"
                for code in pick_lines(client_id, segment, month):
                    qty = PACK[code] * random.randint(1, 4)
                    if client_id == "C10":
                        qty *= 2
                    if client_id == "C03" and month >= date(2026, 8, 1):
                        qty = PACK[code]
                    price = round(PRICE[code] * (1 - discount), 2)
                    rows.append([order_id, day.isoformat(), client_id, code, qty, price])

    rows.sort(key=lambda r: (r[1], r[0], r[3]))
    # зіпсовані рядки – як у реальних вивантаженнях
    rows.append(["Z-9001", "2026-11-20", "C01", "KV-1001", "десять", 320])
    rows.append(["Z-9002", "2026-11-21", "C04", "", 2, 249])
    rows.append(["Z-9003", "2026-13-05", "C06", "KV-2001", 1, 249])

    with open(DATA_DIR / "sales.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "date", "client_id", "code", "qty", "price"])
        w.writerows(rows)

    print(f"products: {len(PRODUCTS)}, clients: {len(CLIENTS)}, sales rows: {len(rows)}")


if __name__ == "__main__":
    main()
