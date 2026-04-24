# check_vector_fn.py
import os
from dotenv import load_dotenv
load_dotenv()
from supabase import create_client

sb = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# Cek dimensi embedding yang tersimpan di DB
print("=== CEK DIMENSI EMBEDDING ===")
result = sb.table("document_chunks")\
    .select("section_label, embedding")\
    .limit(3)\
    .execute()

for r in result.data:
    emb = r['embedding']
    if isinstance(emb, list):
        print(f"  {r['section_label']}: {len(emb)} dims")
    else:
        print(f"  {r['section_label']}: type={type(emb)}, val={str(emb)[:50]}")