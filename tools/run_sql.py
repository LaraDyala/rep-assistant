"""Запускає запити з db/queries.sql на базі db/my_app.db і друкує результати.

Запуск з кореня проєкту:
    python -m tools.run_sql        – усі запити
    python -m tools.run_sql 3      – лише запит №3

Запити розділяються крапкою з комою ;
Запит, у якому в SQL (не в коментарі) ще є пропуск ___, не виконується: скрипт нагадає його заповнити.
"""
import sqlite3
import sys

import pandas as pd

from app import config

QUERIES_FILE = config.BASE_DIR / "db" / "queries.sql"

pd.set_option("display.width", 200)          # ширші таблиці в терміналі
pd.set_option("display.max_columns", 20)


def split_queries(text):
    """Ділить текст файлу на запити. Повертає список (заголовок, sql)."""
    queries = []
    for chunk in text.split(";"):
        if "SELECT" not in chunk.upper():
            continue
        title = ""
        for line in chunk.splitlines():
            line = line.strip()
            if line.startswith("--") and line[2:].strip()[:1].isdigit():
                title = line[2:].strip()
        queries.append((title, chunk.strip()))
    return queries


def main():
    only = int(sys.argv[1]) if len(sys.argv) > 1 else None
    queries = split_queries(QUERIES_FILE.read_text(encoding="utf-8"))

    conn = sqlite3.connect(config.DB_FILE)
    for number, (title, sql) in enumerate(queries, start=1):
        if only is not None and number != only:
            continue
        print("=" * 80)
        print(title or f"Запит {number}")
        code_lines = [l for l in sql.splitlines() if not l.strip().startswith("--")]
        if any("___" in l for l in code_lines):
            print("   ⏳ тут ще є пропуск ___ – заповніть його і збережіть файл")
            continue
        try:
            result = pd.read_sql_query(sql, conn)
        except Exception as error:   # помилка в SQL – показуємо текст і йдемо далі
            print("   ❌ помилка SQL:", error)
            continue
        print(result.to_string(index=False))
        print(f"   ({len(result)} рядків)")
    conn.close()


if __name__ == "__main__":
    main()
