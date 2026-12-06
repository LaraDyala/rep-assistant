# tests/test_brief.py – ТЕСТИ: перевіряємо логіку на маленьких таблицях, де відповідь відома наперед.
# Запуск з кореня проєкту:  python -m pytest -v
import pandas as pd
import pytest

from app.brief import days_since_last_order, make_brief, sleeping_categories, summarize
from app.data_loader import read_query, read_table
from app.exceptions import DataFileError

TODAY = pd.Timestamp("2026-11-25")

# 3 товари – по одному на категорію
PRODUCTS = pd.DataFrame({
    "code": ["A", "B", "S"],
    "category": ["Вимірювання", "Кріплення", "Сад"],
})


def make_sales(rows):
    """Маленька таблиця продажів для тесту. rows – список (order_id, date, code, qty, price)."""
    sales = pd.DataFrame(rows, columns=["order_id", "date", "code", "qty", "price"])
    sales["date"] = pd.to_datetime(sales["date"])
    return sales


def test_summarize_empty():
    result = summarize(make_sales([]))
    assert result == {"turnover": 0, "orders": 0, "avg_order": 0}


def test_summarize_two_orders():
    sales = make_sales([
        ("Z1", "2026-11-01", "A", 2, 100),
        ("Z1", "2026-11-01", "B", 1, 50),
        ("Z2", "2026-11-10", "A", 1, 150),
    ])
    result = summarize(sales)
    assert result["turnover"] == 400
    assert result["orders"] == 2
    assert result["avg_order"] == 200


def test_days_since_last_order():
    sales = make_sales([("Z1", "2026-11-15", "A", 1, 100)])
    assert days_since_last_order(sales, TODAY) == 10
    assert days_since_last_order(make_sales([]), TODAY) is None


def test_seasonal_category_is_not_sleeping():
    sales = make_sales([
        ("Z1", "2026-05-10", "A", 1, 100),   # Вимірювання – давно
        ("Z1", "2026-05-10", "S", 1, 100),   # Сад – давно
        ("Z2", "2026-11-10", "B", 1, 100),   # Кріплення – нещодавно
    ])
    assert sleeping_categories(sales, PRODUCTS, TODAY, seasonal=["Сад"]) == ["Вимірювання"]


def test_overdue_payment_is_first_line():
    # клієнт і згасає, і має сплячу категорію, і прострочив оплату
    sales = make_sales([("Z1", "2026-05-10", "A", 1, 100)])
    lines = make_brief(30, sales, PRODUCTS, TODAY)
    assert lines[0].startswith("⛔")
    assert len(lines) <= 3


def test_quiet_client():
    sales = make_sales([("Z1", "2026-11-20", "A", 1, 100)])
    assert make_brief(0, sales, PRODUCTS, TODAY) == ["✅ Без тривожних змін"]


def test_missing_file_raises_error(tmp_path):
    with pytest.raises(DataFileError):
        read_table(tmp_path / "no_such_file.csv", ["code"])


def test_missing_database_raises_error(tmp_path):
    with pytest.raises(DataFileError):
        read_query(tmp_path / "no_such_file.db", "SELECT 1")
