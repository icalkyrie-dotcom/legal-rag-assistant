# find_working_model.py
import os
import time
from dotenv import load_dotenv
load_dotenv()

from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Kandidat model yang kemungkinan free
candidates = [
    "models/gemma-3-4b-it",
    "models/gemini-2.5-flash-lite",
    "models/gemini-2.0-flash-lite-001",
    "models/gemma-3-12b-it",
    "models/gemma-3-27b-it",
    "models/gemma-3-1b-it",
    "models/gemini-flash-lite-latest",
    "models/gemini-flash-latest",
]

print("Mencari model yang tersedia...\n")

working = None
for model in candidates:
    try:
        print(f"Testing {model}...", end=" ")
        response = client.models.generate_content(
            model=model,
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=50,
            ),
            contents="Jawab dengan satu kata: apa ibu kota Indonesia?"
        )
        print(f"✓ BERHASIL — jawaban: {response.text.strip()}")
        working = model
        break
    except Exception as e:
        if "429" in str(e):
            print(f"✗ Rate limit / quota 0")
        elif "404" in str(e):
            print(f"✗ Model tidak ditemukan")
        else:
            print(f"✗ Error: {str(e)[:60]}")
        time.sleep(2)

print(f"\n{'='*50}")
if working:
    print(f"✓ Gunakan model ini di engine.py:\n  GENERATION_MODEL = \"{working}\"")
else:
    print("✗ Tidak ada model yang berhasil.")
    print("  Kemungkinan: quota harian habis, coba lagi besok.")
    print("  Atau: API key perlu di-upgrade ke paid tier.")