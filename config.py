# config.py
import os

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "your-groq-api-key-here")
MODEL_NAME = "llama-3.3-70b-versatile"
MAX_TOKENS = 1500
CHROMA_DB_PATH = "./data/chroma_db"