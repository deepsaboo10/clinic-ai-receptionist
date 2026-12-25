"""Automated tests. Run with:  venv\\Scripts\\python -m pytest -q"""
import datetime as dt
import json
import os
from types import SimpleNamespace

import pytest

os.environ["GROQ_API_KEY"] = ""  # tests never call a real model


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    import database
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "test.db"))
    database.init_db()
    from fastapi.testclient import TestClient
    import main
    return TestClient(main.app)


FUTURE = (dt.date.today() + dt.timedelta(days=7)).isoformat()
BOOKING = {"doctor_id": 1, "patient_name": "Deep", "patient_phone": "9876543210",
           "date": FUTURE, "time": "10:30"}


def test_doctors(client):
    assert len(client.get("/doctors").json()) == 5
    assert client.get("/doctors", params={"specialty": "derma"}).json()[0]["id"] == 1


def test_booking_and_double_booking(client):
    assert len(client.get("/slots", params={"doctor_id": 1, "date": FUTURE}).json()["free_slots"]) == 10
    assert client.post("/appointments", json=BOOKING).json()["status"] == "confirmed"
    slots = client.get("/slots", params={"doctor_id": 1, "date": FUTURE}).json()["free_slots"]
    assert "10:30" not in slots
    assert client.post("/appointments", json=BOOKING).status_code == 409


def test_bad_input(client):
    assert client.post("/appointments", json={**BOOKING, "time": "09:00"}).status_code == 400
    assert client.post("/appointments", json={**BOOKING, "date": "2020-01-01"}).status_code == 400
    assert client.post("/appointments", json={**BOOKING, "doctor_id": 99}).status_code == 404


def _call(name, args):
    return SimpleNamespace(id="c1", function=SimpleNamespace(name=name, arguments=json.dumps(args)))


def _reply(content=None, tool_calls=None):
    return SimpleNamespace(choices=[SimpleNamespace(
        message=SimpleNamespace(content=content, tool_calls=tool_calls))])


def test_agent_books_through_tools(client, monkeypatch):
    import agent
    script = [_reply(tool_calls=[_call("book_appointment", BOOKING)]),
              _reply(content="<think>x</think>Booked for 10:30.")]
    monkeypatch.setattr(agent, "ask_model", lambda messages: script.pop(0))
    reply, tools = agent.run_agent([{"role": "user", "content": "yes book it"}])
    assert reply == "Booked for 10:30."
    assert tools == ["book_appointment"]
    assert len(client.get("/appointments").json()) == 1


def test_chat_endpoint(client, monkeypatch):
    import agent
    monkeypatch.setattr(agent, "ask_model", lambda messages: _reply(content="Hello!"))
    data = client.post("/chat", json={"messages": [{"role": "user", "content": "hi"}]}).json()
    assert data["reply"] == "Hello!"
