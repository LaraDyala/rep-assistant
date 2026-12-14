# api.py – API на FastAPI: клієнти, бриф, продажі й нотатки після візиту (ДЗ8).
# Запуск з кореня проєкту:  fastapi dev api.py   ->  http://127.0.0.1:8000/docs
#
# Об'єкт застосунку називається api (а не app, як у лекції),
# бо app – це вже наша папка з модулями: from app import config.
import logging
import sqlite3
import time
from datetime import date
from logging.handlers import RotatingFileHandler

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from app import config
from app.brief import make_brief
from app.data_loader import load_all_db
from app.exceptions import DataFileError
from app.models import Brief, Client, Note, NoteIn, NoteUpdate, SaleRow

# ---------- ЛОГУВАННЯ: термінал (INFO і вище) + файл api.log (усе, з DEBUG) ----------
LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"

console = logging.StreamHandler()
console.setLevel(logging.INFO)
file_handler = RotatingFileHandler(
    config.LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
)
file_handler.setLevel(logging.DEBUG)

# чужі бібліотеки (uvicorn, httpx) – лише WARNING і вище, наш логер – усе, з DEBUG
logging.basicConfig(level=logging.WARNING, format=LOG_FORMAT, handlers=[console, file_handler])
log = logging.getLogger("rep_api")
log.setLevel(logging.DEBUG)

api = FastAPI(
    title="Асистент торгового представника – API",
    version="1.0",
    description="Клієнти, бриф перед візитом, продажі й нотатки після візиту. Дані вигадані.",
)


# ---------- З'ЄДНАННЯ З БАЗОЮ: нове на кожен запит (Depends) ----------
def get_db():
    if not config.DB_FILE.exists():
        # без цієї перевірки sqlite3.connect мовчки створив би нову порожню базу
        raise DataFileError(f"Базу не знайдено: {config.DB_FILE}")
    conn = sqlite3.connect(config.DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row            # row["text"] замість row[0]
    try:
        yield conn                            # <- тут виконується ендпоінт
    finally:
        conn.close()                          # завжди, навіть якщо ендпоінт впав


def find_client(db, client_id):
    """Рядок клієнта з бази. Немає такого -> 404."""
    row = db.execute("SELECT * FROM clients WHERE client_id = ?", (client_id,)).fetchone()
    if row is None:
        log.warning("Клієнта %s не знайдено", client_id)   # WARNING: дивно, але працюємо далі
        raise HTTPException(status_code=404, detail="Клієнта не знайдено")
    return row


def find_note(db, note_id):
    """Рядок нотатки з бази. Немає такої -> 404."""
    row = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if row is None:
        log.warning("Нотатку %s не знайдено", note_id)
        raise HTTPException(status_code=404, detail="Нотатку не знайдено")
    return row


# ---------- ЛОГ КОЖНОГО ЗАПИТУ і СТРАХОВКА ВІД НЕПЕРЕДБАЧЕНИХ ПОМИЛОК ----------
@api.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)       # тут виконується ендпоінт
    ms = (time.perf_counter() - start) * 1000
    log.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, response.status_code, ms)
    return response


@api.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    log.exception("Помилка під час %s %s", request.method, request.url.path)
    # клієнту – коротко, без шляхів і traceback; деталі – лише в api.log
    return JSONResponse(status_code=500, content={"detail": "Внутрішня помилка сервера"})


# ---------- СЛУЖБОВЕ ----------
@api.get("/api/health", tags=["службове"], summary="Чи працює API")
def health():
    return {"status": "ok"}


# ---------- КЛІЄНТИ, БРИФ, ПРОДАЖІ (лише читання) ----------
@api.get("/api/clients", tags=["клієнти"], summary="Список клієнтів")
def list_clients(db: sqlite3.Connection = Depends(get_db)) -> list[Client]:
    rows = db.execute("SELECT * FROM clients ORDER BY client_id").fetchall()
    return [Client(**dict(r)) for r in rows]


@api.get("/api/clients/{client_id}", tags=["клієнти"], summary="Один клієнт")
def get_client(client_id: str, db: sqlite3.Connection = Depends(get_db)) -> Client:
    return Client(**dict(find_client(db, client_id)))


@api.get("/api/clients/{client_id}/brief", tags=["клієнти"], summary="Бриф перед візитом")
def get_brief(client_id: str, db: sqlite3.Connection = Depends(get_db)) -> Brief:
    client = find_client(db, client_id)
    sales, _, products, _ = load_all_db(config.DB_FILE)       # логіка брифу працює з pandas
    today = sales["date"].max()                               # дані вигадані: «сьогодні» = останній продаж
    client_sales = sales[sales["client_id"] == client_id]
    lines = make_brief(client["overdue_days"], client_sales, products, today)
    return Brief(client_id=client_id, lines=lines)


@api.get("/api/clients/{client_id}/sales", tags=["клієнти"], summary="Продажі клієнта за період")
def list_sales(
    client_id: str,
    months: int = Query(default=3, ge=1, le=12, description="Скільки останніх місяців: 1…12"),
    db: sqlite3.Connection = Depends(get_db),
) -> list[SaleRow]:
    find_client(db, client_id)
    log.debug("Продажі %s за %s міс.", client_id, months)
    rows = db.execute(
        """SELECT s.date, s.order_id, s.code, p.name, s.qty, s.price
           FROM sales s
           JOIN products p ON p.code = s.code
           WHERE s.client_id = ?
             AND s.date > date((SELECT MAX(date) FROM sales), ?)
           ORDER BY s.date, s.id""",
        (client_id, f"-{months} months"),
    ).fetchall()
    return [SaleRow(**dict(r)) for r in rows]


# ---------- НОТАТКИ ПІСЛЯ ВІЗИТУ: повний CRUD ----------
@api.get("/api/clients/{client_id}/notes", tags=["нотатки"], summary="Нотатки клієнта")
def list_notes(
    client_id: str,
    done: bool | None = Query(default=None, description="Фільтр: виконані чи ні"),
    db: sqlite3.Connection = Depends(get_db),
) -> list[Note]:
    find_client(db, client_id)
    rows = db.execute(
        "SELECT * FROM notes WHERE client_id = ? ORDER BY date DESC, id DESC", (client_id,)
    ).fetchall()
    notes = [Note(**dict(r)) for r in rows]
    if done is not None:                      # None = фільтр не задано
        notes = [n for n in notes if n.done == done]
    return notes


@api.post("/api/clients/{client_id}/notes", status_code=201, tags=["нотатки"], summary="Додати нотатку")
def create_note(client_id: str, data: NoteIn, db: sqlite3.Connection = Depends(get_db)) -> Note:
    find_client(db, client_id)
    today = date.today().isoformat()          # 'РРРР-ММ-ДД'
    cur = db.execute(
        "INSERT INTO notes (client_id, date, text, done) VALUES (?, ?, ?, ?)",
        (client_id, today, data.text, int(data.done)),
    )
    db.commit()                                  # без commit зміни не збережуться в базі
    log.info("Створено нотатку %s для %s", cur.lastrowid, client_id)
    return Note(id=cur.lastrowid, client_id=client_id, date=today, **data.model_dump())


# PUT – замінити ПОВНІСТЮ: клієнт надсилає всі поля
@api.put("/api/notes/{note_id}", tags=["нотатки"], summary="Замінити нотатку повністю")
def replace_note(note_id: int, data: NoteIn, db: sqlite3.Connection = Depends(get_db)) -> Note:
    old = find_note(db, note_id)
    db.execute(
        "UPDATE notes SET text = ?, done = ? WHERE id = ?", (data.text, int(data.done), note_id)
    )
    db.commit()
    log.info("Замінено нотатку %s", note_id)
    return Note(id=note_id, client_id=old["client_id"], date=old["date"], **data.model_dump())


# PATCH – змінити ЧАСТИНУ: лише надіслані поля
@api.patch("/api/notes/{note_id}", tags=["нотатки"], summary="Змінити частину нотатки")
def update_note(note_id: int, data: NoteUpdate, db: sqlite3.Connection = Depends(get_db)) -> Note:
    note = Note(**dict(find_note(db, note_id)))
    changes = data.model_dump(exclude_unset=True)        # лише те, що клієнт справді надіслав
    updated = note.model_copy(update=changes)            # стара нотатка + зміни
    db.execute(
        "UPDATE notes SET text = ?, done = ? WHERE id = ?",
        (updated.text, int(updated.done), note_id),
    )
    db.commit()
    log.info("Оновлено нотатку %s: %s", note_id, changes)
    return updated


# 204 – успіх, тіла у відповіді немає
@api.delete("/api/notes/{note_id}", status_code=204, tags=["нотатки"], summary="Видалити нотатку")
def delete_note(note_id: int, db: sqlite3.Connection = Depends(get_db)) -> None:
    find_note(db, note_id)
    db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    db.commit()
    log.info("Видалено нотатку %s", note_id)
