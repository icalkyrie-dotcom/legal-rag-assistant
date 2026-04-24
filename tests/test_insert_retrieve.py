# test_insert_retrieve.py
import os
from dotenv import load_dotenv
load_dotenv()

from supabase import create_client
from google import genai
from google.genai import types

sb     = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("=== TEST INSERT & RETRIEVE SATU CHUNK ===\n")

# 1. Buat embedding
result = client.models.embed_content(
    model="models/gemini-embedding-001",
    contents="perjanjian jual beli saham perusahaan",
    config=types.EmbedContentConfig(
        task_type="RETRIEVAL_DOCUMENT",
        output_dimensionality=768
    )
)
vector = list(result.embeddings[0].values)
print(f"[1] Embedding dibuat: {len(vector)} dims")
print(f"    Tipe: {type(vector)}, Tipe elemen: {type(vector[0])}")
print(f"    Sample: {vector[:3]}")

# 2. Insert dokumen test
doc = sb.table("documents").insert({
    "title"   : "[TEST] Dokumen Vektor Test",
    "doc_type": "test",
    "metadata": {}
}).execute()
doc_id = doc.data[0]['id']
print(f"\n[2] Dokumen test dibuat: {doc_id}")

# 3. Insert chunk dengan berbagai format vector
formats = {
    "list_float"  : vector,
    "str_bracket" : f"[{','.join(map(str, vector))}]",
}

chunk_ids = {}
for fmt_name, fmt_val in formats.items():
    try:
        chunk = sb.table("document_chunks").insert({
            "document_id"  : doc_id,
            "chunk_index"  : 0,
            "chunk_text"   : "perjanjian jual beli saham perusahaan",
            "section_label": f"Test {fmt_name}",
            "chunk_type"   : "test",
            "embedding"    : fmt_val,
            "token_count"  : 5
        }).execute()
        chunk_ids[fmt_name] = chunk.data[0]['id']
        print(f"\n[3] Insert '{fmt_name}': ✓ ID={chunk.data[0]['id']}")
    except Exception as e:
        print(f"\n[3] Insert '{fmt_name}': ✗ {e}")

# 4. Test retrieve
query_vec = list(client.models.embed_content(
    model="models/gemini-embedding-001",
    contents="perjanjian jual beli saham perusahaan",
    config=types.EmbedContentConfig(
        task_type="RETRIEVAL_QUERY",
        output_dimensionality=768
    )
).embeddings[0].values)

print(f"\n[4] Test vector search:")
r = sb.rpc("search_documents_vector", {
    "query_embedding"     : query_vec,
    "match_count"         : 10,
    "similarity_threshold": -1.0
}).execute()
print(f"    Hasil: {len(r.data)} chunks")
for row in r.data:
    print(f"    → score={row['similarity']:.4f} | {row['section_label']}")

# 5. Cleanup
sb.table("documents").delete().eq("id", doc_id).execute()
print(f"\n[5] Cleanup selesai")