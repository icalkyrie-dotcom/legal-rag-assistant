# check_dims.py
import os
from dotenv import load_dotenv
load_dotenv()

from google import genai
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

result = client.models.embed_content(
    model="models/gemini-embedding-001",
    contents="test"
)
print(f"Dimensi vector: {len(result.embeddings[0].values)}")