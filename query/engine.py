# query/engine.py

import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from query.retriever import retrieve

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
GENERATION_MODEL = "models/gemma-3-4b-it"

def build_context(chunks: list[dict]) -> str:
    if not chunks:
        return ""
    parts = []
    for i, chunk in enumerate(chunks, 1):
        parts.append(
            f"[Dokumen {i}: {chunk['doc_title']} — {chunk['section_label']} | Tipe: {chunk['chunk_type']}]\n"
            f"{chunk['chunk_text']}"
        )
    return "\n\n---\n\n".join(parts)

def query(
    user_query : str,
    mode       : str   = "retrieval",
    top_k      : int   = 6,
    threshold  : float = 0.25
) -> dict:
    chunks = retrieve(user_query, top_k=top_k, threshold=threshold)

    if not chunks:
        return {
            "answer"     : "Informasi ini tidak ditemukan dalam dokumen yang tersedia.",
            "sources"    : [],
            "chunks_used": 0
        }

    context = build_context(chunks)

    if mode == "retrieval":
        system_role = "Kamu adalah robot ekstraksi data hukum. TUGASMU HANYA MEMBACA TEKS YANG DIBERIKAN."
        rules = """ATURAN MUTLAK:
1. JANGAN PERNAH menambahkan informasi yang tidak tertulis secara eksplisit dalam "KONTEKS DOKUMEN".
2. Jika pertanyaan meminta hal yang tidak ada di konteks, jawab: "Informasi ini tidak ditemukan dalam dokumen yang tersedia."
3. Selalu sebutkan sumber dengan format: [Sumber: nama dokumen — nama pasal]."""
        temp = 0.1

    elif mode == "review":
        system_role = "Kamu adalah auditor hukum senior yang bertugas mereview kontrak."
        rules = """ATURAN MUTLAK:
1. Analisis "KONTEKS DOKUMEN" dan evaluasi risiko atau kejanggalannya.
2. WAJIB menggunakan format berikut dalam menjawab:
   ⚠️ RISIKO — [Klausul yang berpotensi merugikan/tidak standar]
   ✅ STANDAR — [Klausul yang sudah sesuai]
   📝 PERHATIAN — [Bagian yang ambigu atau perlu klarifikasi]
3. Sebutkan sumber untuk setiap poin analisis [Sumber: nama dokumen — nama pasal].
4. Jangan menulis kalimat 'Informasi tidak ditemukan' jika kamu sudah memberikan analisis."""
        temp = 0.3

    elif mode == "drafting":
        system_role = "Kamu adalah legal drafter profesional."
        rules = """ATURAN MUTLAK:
1. Buat draf pasal atau klausul baru berdasarkan referensi di "KONTEKS DOKUMEN" dan instruksi user.
2. Gunakan bahasa hukum yang formal, tegas, dan terstruktur.
3. TUGASMU ADALAH MENULIS DRAF. Jangan menolak menjawab dengan alasan 'informasi tidak ditemukan'.
4. Cantumkan [Sumber: nama dokumen — nama pasal] di akhir draf sebagai referensi dasar pemikiranmu."""
        temp = 0.4
    combined_input = f"""{system_role}

{rules}

PERTANYAAN / INSTRUKSI:
{user_query}

KONTEKS DOKUMEN:
{context}

JAWAB SEKARANG:"""

    answer      = None
    max_retries = 3

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=GENERATION_MODEL,
                config=types.GenerateContentConfig(
                    temperature=temp,
                    max_output_tokens=2000,
                ),
                contents=combined_input
            )
            answer = response.text
            break
        except Exception as e:
            if "429" in str(e) and attempt < max_retries - 1:
                wait = 60 * (attempt + 1)
                time.sleep(wait)
            else:
                raise

    if not answer:
        answer = "Gagal mendapatkan respons dari model."

    sources = []
    seen    = set()
    for chunk in chunks:
        key = f"{chunk['document_id']}_{chunk['section_label']}"
        if key not in seen:
            seen.add(key)
            sources.append({
                "document": chunk["doc_title"],
                "section" : chunk["section_label"],
                "type"    : chunk["chunk_type"],
                "score"   : round(chunk["similarity"], 3)
            })

    return {
        "answer"     : answer,
        "sources"    : sources,
        "chunks_used": len(chunks)
    }