from fastapi import FastAPI
from pydantic import BaseModel
import json
import os

app = FastAPI(title="Cyber Security Chatbot")

# --- CONFIGURATION ---
# This ensures the code finds the file relative to the script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, "cyber_data.json")

class Message(BaseModel):
    message: str

# --- LOAD DATA SAFELY ---
def load_data():
    # Check if file exists
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error reading JSON: {e}")
            return None
    return None

# Load data once when the app starts
data = load_data()

# --- ROUTES ---

@app.get("/")
def home():
    status = "Database loaded" if data else "Error: cyber_data.json not found"
    return {
        "status": "Cyber Chatbot is running",
        "db_status": status
    }

@app.post("/chat")
def chat(payload: Message):
    user_msg = payload.message.lower()
    
    # Fallback if database failed to load (prevents crash)
    if not data:
        return {
            "user": user_msg, 
            "bot": "System Error: Knowledge base not found. Please ensure 'cyber_data.json' is in the GitHub repository."
        }

    responses = data.get("responses", {})
    
    # Keyword matching logic
    bot_response = "I don't understand that cyber topic yet."
    
    # Simple keyword search
    for key, value in responses.items():
        if key in user_msg:
            bot_response = value
            break
            
    # IMPORTANT: We do NOT save to file here.
    # This prevents the "Read-Only File System" error on Vercel.
    return {"user": user_msg, "bot": bot_response}

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

# your existing code...

handler = Mangum(app)
