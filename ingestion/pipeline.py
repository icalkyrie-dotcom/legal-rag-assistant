import os
import hashlib
import time
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client
from google import genai
from google.genai import types
import pdfplumber

from ingestion.chunker import legal_chunker, clean_legal_text

load_dotenv()

sb     = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

EMBED_MODEL = "models/gemini-embedding-001"
EMBED_DIMS  = 768


def ingest_document(file_path: str, title: str, doc_type: str, metadata: dict = {}) -> str:
    """
    Pipeline utama ingestion.
    Menerima path PDF, return document_id kalau berhasil.
    
    doc_type: 'kontrak' | 'akta' | 'perjanjian' | 'template'
    """
    print(f"\n{'='*50}")
    print(f"INGESTING: {Path(file_path).name}")
    print(f"{'='*50}")

    file_hash = _compute_hash(file_path)
    existing  = sb.table("documents").select("id, title").eq("file_hash", file_hash).execute()

    if existing.data:
        print(f"⚠ Dokumen sudah ada sebelumnya: {existing.data[0]['title']}")
        print(f"  Document ID: {existing.data[0]['id']}")
        return existing.data[0]['id']

    print("\n[1/4] Mengekstrak teks dari PDF...")
    raw_text = _extract_text(file_path)
    word_count = len(raw_text.split())
    print(f"      ✓ {word_count} kata berhasil diekstrak")

    if word_count < 20:
        print("      ✗ GAGAL: Teks terlalu sedikit. Kemungkinan PDF berupa scan/gambar.")
        print("        Solusi: gunakan PDF yang punya text layer (bukan scan).")
        return None

    print("\n[2/4] Cleaning teks & memotong dokumen...")
    cleaned_text = clean_legal_text(raw_text)
    chunks       = legal_chunker(cleaned_text, max_words=350)
    print(f"      ✓ {len(chunks)} chunks dibuat (legal-aware)")

    from collections import Counter
    type_counts = Counter(c['chunk_type'] for c in chunks)
    for ctype, count in type_counts.items():
        print(f"        → {ctype}: {count} chunks")

    print("\n[3/4] Menyimpan dokumen ke database...")
    doc_resp = sb.table("documents").insert({
        "title"    : title,
        "doc_type" : doc_type,
        "file_path": str(file_path),
        "file_hash": file_hash,
        "metadata" : metadata
    }).execute()

    doc_id = doc_resp.data[0]['id']
    print(f"      ✓ Document ID: {doc_id}")

    print(f"\n[4/4] Membuat embedding & menyimpan {len(chunks)} chunks...")
    _embed_and_save(chunks, doc_id)

    print(f"\n✓ SELESAI: '{title}' berhasil di-ingest ({len(chunks)} chunks)")
    return doc_id


def _extract_text(file_path: str) -> str:
    """Ekstrak teks dari PDF page by page menggunakan pdfplumber."""
    pages_text = []

    with pdfplumber.open(file_path) as pdf:
        total_pages = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                pages_text.append(text)
            print(f"      Halaman {i+1}/{total_pages}...", end='\r')

    print()  # newline setelah progress
    return '\n\n'.join(pages_text)


def _embed_and_save(chunks: list[dict], doc_id: str):
    """
    Embed tiap chunk satu per satu dan langsung simpan ke Supabase.
    Pakai delay kecil antar request untuk avoid rate limit Gemini.
    """
    batch_size = 10  # simpan ke DB setiap 10 chunks

    records_buffer = []

    for i, chunk in enumerate(chunks):
        try:
            result = client.models.embed_content(
                model=EMBED_MODEL,
                contents=chunk['text'],
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT",
                    output_dimensionality=EMBED_DIMS
                )
            )
            vector = list(result.embeddings[0].values)

        except Exception as e:
            print(f"\n      ✗ Gagal embed chunk {i}: {e}")
            continue

        records_buffer.append({
            "document_id"  : doc_id,
            "chunk_index"  : chunk.get('chunk_index', i),
            "chunk_text"   : chunk['text'],
            "section_label": chunk.get('section_label', f"Bagian {i+1}"),
            "chunk_type"   : chunk.get('chunk_type', 'clause'),
            "embedding"    : list(vector),
            "token_count"  : chunk.get('token_count', len(chunk['text'].split())),
            "metadata"     : {}
        })

        if len(records_buffer) >= batch_size:
            sb.table("document_chunks").insert(records_buffer).execute()
            print(f"      ✓ Chunk {i - batch_size + 2}–{i+1} tersimpan")
            records_buffer = []

        time.sleep(0.3)

    if records_buffer:
        sb.table("document_chunks").insert(records_buffer).execute()
        print(f"      ✓ Sisa {len(records_buffer)} chunk tersimpan")


def _compute_hash(file_path: str) -> str:
    """Hitung SHA256 hash file untuk deteksi duplikat."""
    with open(file_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()