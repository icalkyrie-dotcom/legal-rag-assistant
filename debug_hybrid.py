# debug_hybrid.py
import os
from dotenv import load_dotenv
load_dotenv()
from supabase import create_client

sb = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# Test 1: Apakah FTS function ada?
print("=== TEST FTS FUNCTION ===")
try:
    result = sb.rpc("search_documents_fts", {
        "search_query": "arbitrase",
        "match_count": 3
    }).execute()
    print(f"FTS result count: {len(result.data)}")
    for r in result.data:
        print(f"  → {r['doc_title']} — {r['section_label']}")
except Exception as e:
    print(f"ERROR: {e}")

# Test 2: Apakah ts_vector kolom terisi?
print("\n=== TEST TS_VECTOR ===")
try:
    result = sb.table("document_chunks")\
        .select("section_label, chunk_text")\
        .limit(3)\
        .execute()
    for r in result.data:
        print(f"  → {r['section_label']}: {r['chunk_text'][:80]}")
except Exception as e:
    print(f"ERROR: {e}")

# Test 3: Apakah PASAL 11 ada di DB?
print("\n=== TEST PASAL 11 ADA? ===")
try:
    result = sb.table("document_chunks")\
        .select("section_label, chunk_text")\
        .ilike("section_label", "%11%")\
        .execute()
    print(f"Chunks dengan '11' di label: {len(result.data)}")
    for r in result.data:
        print(f"  → {r['section_label']}: {r['chunk_text'][:100]}")
except Exception as e:
    print(f"ERROR: {e}")