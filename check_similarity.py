# check_similarity.py
import os
from dotenv import load_dotenv
load_dotenv()

from supabase import create_client
from google import genai
from google.genai import types

sb     = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Ambil raw similarity TANPA threshold
result = client.models.embed_content(
    model="models/gemini-embedding-001",
    contents="siapa direksi komisaris perusahaan",
    config=types.EmbedContentConfig(
        task_type="RETRIEVAL_QUERY",
        output_dimensionality=768
    )
)
vec = result.embeddings[0].values

# Bypass function, query langsung dengan threshold 0
rows = sb.rpc("search_documents_vector", {
    "query_embedding"     : vec,
    "match_count"         : 37,
    "similarity_threshold": -1.0
}).execute()

print(f"Total hasil (no threshold): {len(rows.data)}\n")
print("Top 10 similarity scores:")
for r in rows.data[:10]:
    print(f"  {r['similarity']:.4f} | {r['section_label']}")