# diagnose_root.py
import os
from dotenv import load_dotenv
load_dotenv()

from supabase import create_client
from google import genai
from google.genai import types

sb     = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

QUERY = "siapa saja direksi dan komisaris PT Neusoft"

print("=" * 55)
print("ROOT CAUSE DIAGNOSTIC")
print("=" * 55)

# CEK 1: Berapa total chunks di database?
total = sb.table("document_chunks").select("id", count="exact").execute()
print(f"\n[1] Total chunks di DB     : {total.count}")

# CEK 2: Vector search — berapa yang lolos threshold?
print(f"\n[2] Vector search test (threshold 0.3):")
result = client.models.embed_content(
    model="models/gemini-embedding-001",
    contents=QUERY,
    config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY", output_dimensionality=768)
)
vec = result.embeddings[0].values

for threshold in [0.5, 0.4, 0.3, 0.2, 0.1]:
    r = sb.rpc("search_documents_vector", {
        "query_embedding": vec,
        "match_count": 10,
        "similarity_threshold": threshold
    }).execute()
    print(f"   threshold {threshold} → {len(r.data)} chunks")

# CEK 3: FTS search — berapa yang ketemu?
print(f"\n[3] FTS search test:")
for kw in ["direksi komisaris", "Zhang Liang", "PASAL 7", "arbitrase"]:
    try:
        r = sb.rpc("search_documents_fts", {
            "search_query": kw,
            "match_count": 10
        }).execute()
        print(f"   '{kw}' → {len(r.data)} chunks")
    except Exception as e:
        print(f"   '{kw}' → ERROR: {e}")

# CEK 4: Lihat sample section_label yang ada
print(f"\n[4] Sample section labels di DB:")
rows = sb.table("document_chunks").select("section_label, chunk_type").limit(20).execute()
for r in rows.data:
    print(f"   [{r['chunk_type']}] {r['section_label']}")