# app/data_loader.py – ДАНІ: читає CSV через pandas і відсіює зіпсовані рядки.
import pandas as pd

from app.exceptions import DataFileError


def read_table(path, required_columns):
    """Читає CSV у таблицю. Перевіряє, що є всі потрібні стовпці.

    Немає файлу            -> DataFileError
    Немає потрібних стовпців -> DataFileError
    """
    try:
        df = pd.read_csv(path)
    except FileNotFoundError as error:
        raise DataFileError(f"Файл не знайдено: {path}") from error

    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        raise DataFileError(f"У файлі {path.name} немає стовпців: {', '.join(missing)}")

    return df


def load_sales(path):
    """Читає продажі. Повертає (good, warnings).

    good     – таблиця лише з правильними рядками; qty і price – числа, date – дата
    warnings – список текстів про пропущені рядки
    """
    df = read_table(path, ["order_id", "date", "client_id", "code", "qty", "price"])

    df["qty"] = pd.to_numeric(df["qty"], errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    bad = df["qty"].isna() | df["price"].isna() | df["date"].isna() | df["code"].isna() | df["client_id"].isna()

    warnings = []
    for i, row in df[bad].iterrows():
        warnings.append(f"Рядок {i + 2}, замовлення {row['order_id']}: неправильні дані – пропущено")

    good = df[~bad].copy()
    good["qty"] = good["qty"].astype(int)
    return good, warnings


def load_all(sales_path, products_path, clients_path):
    """Читає всі три файли. Повертає (sales, warnings, products, clients).

    Будь-яка проблема з файлом -> DataFileError (з read_table).
    """
    sales, warnings = load_sales(sales_path)
    products = read_table(products_path, ["code", "name", "category", "price", "pack_qty"])
    clients = read_table(clients_path, ["client_id", "name", "city", "segment", "overdue_days"])
    return sales, warnings, products, clients
