# api/index.py
import os
import sys
import traceback
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Optionally use Mangum if you deploy to a Lambda-like environment.
# Vercel doesn't require Mangum, but having it won't hurt as long as
# mangum is in requirements.txt.
try:
    from mangum import Mangum
    _HAS_MANGUM = True
except Exception:
    _HAS_MANGUM = False

# --- DEBUG / startup diagnostics (prints go to Vercel runtime logs) ---
print("DEBUG: Starting process. PID:", os.getpid(), "PYTHONPATH:", os.environ.get("PYTHONPATH"))
sys.stdout.flush()

# --- FastAPI app setup ---
app = FastAPI(title="Cyber Security Chatbot")

# Allow CORS from anywhere for testing (adjust origins for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],            # change to your frontend origin in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, "cyber_data.json")

class Message(BaseModel):
    message: str

# --- LOAD DATA SAFELY ---
def load_data():
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            # Print full traceback to logs for debugging
            print("DEBUG: Exception while reading cyber_data.json:", e)
            traceback.print_exc()
            sys.stdout.flush()
            return None
    else:
        print(f"DEBUG: cyber_data.json not found at {JSON_PATH}")
        sys.stdout.flush()
    return None

# Load data once when the app starts (safe to be None)
data = load_data()

# --- ROUTES ---

@app.get("/")
def home():
    status = "Database loaded" if data else "Error: cyber_data.json not found or unreadable"
    return {
        "status": "Cyber Chatbot is running",
        "db_status": status
    }

@app.post("/chat")
def chat(payload: Message):
    try:
        user_msg = payload.message.lower().strip()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payload")

    if not data:
        return {
            "user": user_msg,
            "bot": "System Error: Knowledge base not found. Please ensure 'cyber_data.json' is present in the repository."
        }

    responses = data.get("responses", {}) or {}

    # Basic keyword search (word boundary safe)
    bot_response = "I don't understand that cyber topic yet."
    for key, value in responses.items():
        # do a safe substring match; you can improve with regex or fuzzy matching later
        if key.lower() in user_msg:
            bot_response = value
            break

    return {"user": user_msg, "bot": bot_response}

# Optional healthcheck for Vercel / monitoring
@app.get("/healthz")
def healthz():
    return {"ok": True, "db_loaded": bool(data)}

# If you want to run locally with `uvicorn api.index:app --reload` the app variable is exposed.
# If Mangum is available (e.g., for certain serverless adapters) expose a handler too.
if _HAS_MANGUM:
    handler = Mangum(app)
else:
    # Provide a fallback name so other platforms expecting "handler" won't crash.
    handler = None

# Allow running locally: `python api/index.py` (dev only)
if __name__ == "__main__":
    # Run a simple debug server when executed directly (not used by Vercel)
    import uvicorn
    uvicorn.run("api.index:app", host="0.0.0.0", port=8000, reload=True)
