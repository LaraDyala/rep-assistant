# app/models.py – ФОРМА ДАНИХ для API: моделі Pydantic.
# Pydantic перевіряє дані за типами: неправильні -> відповідь 422 з поясненням.
from pydantic import BaseModel, Field


class Client(BaseModel):
    """Клієнт – як у таблиці clients."""
    client_id: str
    name: str
    city: str
    segment: str
    overdue_days: int


class Brief(BaseModel):
    """Бриф перед візитом: до 3 коротких рядків."""
    client_id: str
    lines: list[str]


class SaleRow(BaseModel):
    """Один рядок продажу з назвою товару."""
    date: str
    order_id: str
    code: str
    name: str
    qty: int
    price: float


class NoteIn(BaseModel):
    """Що клієнт API надсилає в POST і PUT: нова нотатка після візиту."""
    text: str = Field(min_length=1, max_length=500, examples=["Цікавились рівнями, привезти каталог"])
    done: bool = False


class NoteUpdate(BaseModel):
    """PATCH: усі поля необов'язкові, змінюємо лише надіслане."""
    text: str | None = Field(default=None, min_length=1, max_length=500)
    done: bool | None = None


class Note(NoteIn):
    """Що повертає сервер: NoteIn + id, клієнт і дата."""
    id: int
    client_id: str
    date: str
