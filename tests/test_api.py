# tests/test_api.py – ТЕСТИ API (ДЗ8): запити йдуть через TestClient, без запуску сервера.
# Кожен тест працює з КОПІЄЮ бази в тимчасовій папці, тож справжня db/my_app.db не змінюється.
# Запуск з кореня проєкту:  python -m pytest -v
import shutil

import pytest
from fastapi.testclient import TestClient

from api import api
from app import config


@pytest.fixture
def client(tmp_path, monkeypatch):
    """TestClient, який працює з копією бази."""
    test_db = tmp_path / "test.db"
    shutil.copy(config.DB_FILE, test_db)
    monkeypatch.setattr(config, "DB_FILE", test_db)    # на час тесту API бачить копію
    return TestClient(api)


def test_brief_for_overdue_client(client):
    response = client.get("/api/clients/C07/brief")
    assert response.status_code == 200
    assert "Прострочена оплата 47 дн." in response.json()["lines"][0]


def test_unknown_client_returns_404(client):
    response = client.get("/api/clients/C99/notes")
    assert response.status_code == 404
    assert response.json()["detail"] == "Клієнта не знайдено"


def test_create_note_returns_201(client):
    response = client.post("/api/clients/C02/notes", json={"text": "Привезти каталог"})
    assert response.status_code == 201
    note = response.json()
    assert note["text"] == "Привезти каталог"
    assert note["done"] is False

    notes = client.get("/api/clients/C02/notes").json()    # нова нотатка є в списку
    assert note["id"] in [n["id"] for n in notes]


def test_empty_note_returns_422(client):
    response = client.post("/api/clients/C02/notes", json={"text": ""})
    assert response.status_code == 422


def test_patch_changes_only_done(client):
    note = client.post("/api/clients/C02/notes", json={"text": "Передзвонити"}).json()
    response = client.patch(f"/api/notes/{note['id']}", json={"done": True})
    assert response.status_code == 200
    assert response.json()["done"] is True
    assert response.json()["text"] == "Передзвонити"        # текст лишився як був


def test_delete_then_404(client):
    note = client.post("/api/clients/C02/notes", json={"text": "Тимчасова"}).json()
    assert client.delete(f"/api/notes/{note['id']}").status_code == 204
    assert client.delete(f"/api/notes/{note['id']}").status_code == 404


def test_months_out_of_range_returns_422(client):
    response = client.get("/api/clients/C02/sales", params={"months": 13})
    assert response.status_code == 422
