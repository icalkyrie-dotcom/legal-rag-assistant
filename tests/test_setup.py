import os
from dotenv import load_dotenv
load_dotenv()

print("=" * 50)
print("PHASE 1 — INTEGRATION TEST")
print("=" * 50)

# ── TEST 1: Supabase ─────────────────────────────────
print("\n[1/3] Testing Supabase...")
sb = None
try:
    from supabase import create_client
    sb = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
    sb.table("documents").select("id").limit(1).execute()
    print("     ✓ Supabase Connected")
except Exception as e:
    print(f"     ✗ Supabase Error: {e}")

# ── TEST 2: Gemini Embedding ──────────────────────────
print("\n[2/3] Testing Gemini (gemini-embedding-001)...")
vector = None
try:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    result = client.models.embed_content(
        model="models/gemini-embedding-001",
        contents="perjanjian jual beli tanah",
        config=types.EmbedContentConfig(output_dimensionality=768)
    )
    vector = result.embeddings[0].values
    print(f"     ✓ Embedding OK — dimensions: {len(vector)}")
except Exception as e:
    print(f"     ✗ Gemini Error: {e}")

# ── TEST 3: Vector Write to Supabase ─────────────────
print("\n[3/3] Testing Vector Write...")
if sb is None or vector is None:
    print("     ✗ Skipped — fix errors above first")
else:
    try:
        doc_resp = sb.table("documents").insert({
            "title": "[TEST] Dokumen Uji Coba",
            "doc_type": "test",
            "metadata": {"note": "hapus setelah test"}
        }).execute()
        doc_id = doc_resp.data[0]["id"]

        sb.table("document_chunks").insert({
            "document_id": doc_id,
            "chunk_index": 0,
            "chunk_text": "Para pihak sepakat melaksanakan perjanjian dengan itikad baik.",
            "section_label": "Pasal Uji",
            "chunk_type": "test",
            "embedding": vector,
            "token_count": 10
        }).execute()

        sb.table("documents").delete().eq("id", doc_id).execute()
        print("     ✓ Insert + delete berhasil")
    except Exception as e:
        print(f"     ✗ Vector Error: {e}")

print("\n" + "=" * 50)
print("Semua ✓ = Fase 1 selesai. Lanjut ke Fase 2.")
print("=" * 50)