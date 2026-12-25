import datetime as dt
import json
import os
import re

from dotenv import load_dotenv
from fastapi import HTTPException
from openai import OpenAI

from main import list_doctors, free_slots, book_appointment, BookingRequest

load_dotenv()

# If a Groq key is in .env, use Groq's fast servers. Otherwise use Ollama on this laptop.
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
if GROQ_API_KEY:
    client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=GROQ_API_KEY)
    MODEL = os.getenv("MODEL", "llama-3.3-70b-versatile")
else:
    client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
    MODEL = os.getenv("MODEL", "qwen3:4b")

print(f"AI receptionist using model: {MODEL} ({'Groq' if GROQ_API_KEY else 'Ollama'})")


def system_prompt():
    today = dt.date.today()
    doctors = "\n".join(f"- id {d['id']}: {d['name']} ({d['specialty']})"
                        for d in list_doctors())
    prompt = f"""You are the friendly AI receptionist of City Care Clinic.
Today is {today.strftime('%A')}, {today.isoformat()}.
Clinic doctors (use these ids directly, no need to look them up):
{doctors}
Clinic hours: 10:00-12:30 and 16:00-17:30, in 30-minute slots.
Rules:
- Ask one short question at a time.
- Keep every reply to 1-2 short sentences, because replies may be spoken aloud.
- If the patient describes symptoms, suggest the matching doctor from the list.
  Never give a diagnosis or medical advice.
- Always use check_slots before offering times. Never invent times.
- Before booking, collect name and phone, repeat doctor, date and time, and ask to confirm.
- Only call book_appointment after the patient says yes.
- Dates for tools must be in YYYY-MM-DD format, times in HH:MM format."""
    if MODEL.startswith("qwen3"):
        prompt += "\n/no_think"
    return prompt


TOOLS = [
    {"type": "function", "function": {
        "name": "check_slots",
        "description": "Get free appointment times for a doctor on a date (YYYY-MM-DD).",
        "parameters": {"type": "object",
                       "properties": {"doctor_id": {"type": "integer"},
                                      "date": {"type": "string"}},
                       "required": ["doctor_id", "date"]}}},
    {"type": "function", "function": {
        "name": "book_appointment",
        "description": "Book an appointment. Only call after the patient has confirmed.",
        "parameters": {"type": "object",
                       "properties": {"doctor_id": {"type": "integer"},
                                      "patient_name": {"type": "string"},
                                      "patient_phone": {"type": "string"},
                                      "date": {"type": "string"},
                                      "time": {"type": "string"}},
                       "required": ["doctor_id", "patient_name", "patient_phone",
                                    "date", "time"]}}},
]


def run_tool(name, args):
    try:
        if name == "check_slots":
            return free_slots(int(args["doctor_id"]), dt.date.fromisoformat(args["date"]))
        if name == "book_appointment":
            return book_appointment(BookingRequest(**args))
        return {"error": f"Unknown tool: {name}"}
    except HTTPException as e:
        return {"error": e.detail}
    except Exception as e:
        return {"error": str(e)}


def clean(text):
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def ask_model(messages):
    for attempt in range(2):
        try:
            return client.chat.completions.create(
                model=MODEL, messages=messages, tools=TOOLS,
                max_tokens=300, temperature=0.3)
        except Exception:
            if attempt == 1:
                raise


def run_agent(history):
    messages = [{"role": "system", "content": system_prompt()}] + history[-12:]
    tools_used = []
    for _ in range(6):
        msg = ask_model(messages).choices[0].message
        if not msg.tool_calls:
            return clean(msg.content), tools_used
        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [{"id": c.id, "type": "function",
                            "function": {"name": c.function.name,
                                         "arguments": c.function.arguments or "{}"}}
                           for c in msg.tool_calls]})
        for call in msg.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            tools_used.append(call.function.name)
            result = run_tool(call.function.name, args)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result)})
    return "Sorry, I'm having trouble right now. Please try again.", tools_used
