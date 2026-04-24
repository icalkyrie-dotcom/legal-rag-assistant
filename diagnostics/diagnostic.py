# diagnostic.py
import os
from dotenv import load_dotenv
load_dotenv()

from google import genai

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("Model yang tersedia untuk API key kamu:\n")
for model in client.models.list():
    if "embed" in model.name.lower():
        print(f"  → {model.name}")