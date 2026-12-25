import datetime as dt
import sqlite3
import time

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from database import get_db, init_db, SLOT_TIMES

app = FastAPI(title="Clinic AI Receptionist")
init_db()


class BookingRequest(BaseModel):
    doctor_id: int
    patient_name: str
    patient_phone: str
    date: dt.date
    time: str


class ChatRequest(BaseModel):
    messages: list[dict]


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/chat-ui")
def chat_page():
    return FileResponse("index.html")


@app.get("/doctors")
def list_doctors(specialty: str | None = None):
    conn = get_db()
    if specialty:
        rows = conn.execute("SELECT * FROM doctors WHERE specialty LIKE ?",
                            (f"%{specialty}%",)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM doctors").fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.get("/slots")
def free_slots(doctor_id: int, date: dt.date):
    conn = get_db()
    rows = conn.execute("SELECT time FROM appointments WHERE doctor_id = ? AND date = ?",
                        (doctor_id, date.isoformat())).fetchall()
    conn.close()
    booked = {row["time"] for row in rows}
    free = [t for t in SLOT_TIMES if t not in booked]
    return {"doctor_id": doctor_id, "date": date.isoformat(), "free_slots": free}


@app.post("/appointments")
def book_appointment(req: BookingRequest):
    if req.time not in SLOT_TIMES:
        raise HTTPException(status_code=400, detail=f"Invalid time. Choose from {SLOT_TIMES}")
    if req.date < dt.date.today():
        raise HTTPException(status_code=400, detail="Cannot book a date in the past")

    conn = get_db()
    doctor = conn.execute("SELECT * FROM doctors WHERE id = ?", (req.doctor_id,)).fetchone()
    if doctor is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Doctor not found")

    try:
        cursor = conn.execute(
            "INSERT INTO appointments (doctor_id, patient_name, patient_phone, date, time) "
            "VALUES (?, ?, ?, ?, ?)",
            (req.doctor_id, req.patient_name, req.patient_phone, req.date.isoformat(), req.time))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="This slot is already booked")
    finally:
        conn.close()

    return {"appointment_id": cursor.lastrowid, "doctor": doctor["name"],
            "date": req.date.isoformat(), "time": req.time, "status": "confirmed"}


@app.get("/appointments")
def list_appointments(doctor_id: int | None = None):
    conn = get_db()
    query = ("SELECT a.id, d.name AS doctor, a.patient_name, a.patient_phone, a.date, a.time "
             "FROM appointments a JOIN doctors d ON a.doctor_id = d.id")
    if doctor_id:
        rows = conn.execute(query + " WHERE a.doctor_id = ? ORDER BY a.date, a.time",
                            (doctor_id,)).fetchall()
    else:
        rows = conn.execute(query + " ORDER BY a.date, a.time").fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/chat")
def chat(req: ChatRequest):
    start = time.time()
    try:
        from agent import run_agent
        reply, tools_used = run_agent(req.messages)
    except Exception as e:
        print("CHAT ERROR:", repr(e))
        return {"reply": f"Error: {e}", "tools_used": [], "seconds": 0}
    seconds = round(time.time() - start, 1)
    print(f"Reply took {seconds} seconds")
    return {"reply": reply, "tools_used": tools_used, "seconds": seconds}
