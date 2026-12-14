# app/config.py – шляхи проєкту через pathlib: BASE_DIR і DATA_FILE.
from pathlib import Path

# config.py лежить у app/, тож корінь проєкту на рівень вище:
# .resolve() – повний шлях до цього файлу
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PRODUCTS_FILE = DATA_DIR / "products.csv"
CLIENTS_FILE = DATA_DIR / "clients.csv"
SALES_FILE = DATA_DIR / "sales.csv"
SEASONAL_CATEGORIES = ["Сад"]   # не вважаємо «сплячими» поза сезоном
INACTIVE_DAYS = 45              # стільки днів без замовлень = клієнт згасає
DB_FILE = BASE_DIR / "db" / "my_app.db"   # база SQLite (ДЗ7)
LOG_FILE = BASE_DIR / "api.log"         # лог API (ДЗ8)
