# City Care Clinic: AI Receptionist (Chat + Voice)

An AI receptionist that books clinic appointments by text chat or by voice.
The patient describes the problem, the assistant suggests the right doctor,
checks real availability and books a slot. It never invents doctors or times.

**Demo video:** https://drive.google.com/file/d/1RsvAZ4zdi1e3-8mKG94lYF-uHwG5wsXx/view?usp=sharing 
## Features
- Book appointments by chat or by voice (speech-to-text and text-to-speech, Indian English)
- Suggests a doctor from the patient's symptoms (no diagnosis)
- Checks live slot availability before offering times
- Confirms name, phone, doctor, date and time before booking
- Double booking prevented at the database level
- Shows reply time and which tools the AI used
- Automated tests for the booking engine and the agent loop

## Tech stack
- **Backend:** Python, FastAPI, Pydantic
- **Database:** SQLite
- **LLM:** open-source model (GPT-OSS 20B) served by Groq, or a local model through Ollama
- **AI pattern:** tool calling with an agent loop
- **Frontend:** HTML, CSS, JavaScript, Web Speech API for voice
- **Testing:** pytest

## How it works
1. The patient types or speaks on the chat page.
2. The page sends the conversation to the `/chat` endpoint.
3. The agent sends it to the LLM with the doctor list and two tools:
   `check_slots` and `book_appointment`.
4. When the LLM asks for a tool, the backend runs the real function on the
   database and returns the result to the LLM.
5. The LLM turns the result into a short reply, which is shown and spoken.

## Key design decisions
- **The AI never writes to the database directly.** It can only call validated
  booking functions, so it cannot invent slots or bookings.
- **No double booking:** a `UNIQUE (doctor_id, date, time)` constraint rejects a
  second booking even if two requests arrive at the same moment.
- **Latency:** a local 8B model on a laptop CPU took over 60 s per reply.
  I put the doctor list in the prompt (removing one tool round-trip), capped
  history and reply length, and moved inference to Groq, bringing replies to
  about  1.1s. The provider is switched through `.env` without code changes,
  because both use the same OpenAI-compatible API.
- **Safety limits:** at most 6 tool rounds per reply, and the prompt forbids diagnosis.

## Run it (Windows)
1. Install Python 3.11 or newer.
2. Get a free API key at https://console.groq.com, copy `.env.example` to `.env`,
   and paste the key after `GROQ_API_KEY=`.
   (Or leave it empty and install [Ollama](https://ollama.com) with `ollama pull qwen3:4b`.)
3. Double-click `start.bat`. It installs everything and opens http://127.0.0.1:8000

Use Chrome or Edge for voice. API docs: http://127.0.0.1:8000/docs

Run the tests with `venv\Scripts\python -m pytest -q`.

## Future improvements
- Real phone calls with LiveKit, local Whisper (speech-to-text) and Kokoro (text-to-speech)
- Doctor dashboard and patient/doctor login
- Hindi and Hinglish support
- Streaming replies to reduce waiting time
