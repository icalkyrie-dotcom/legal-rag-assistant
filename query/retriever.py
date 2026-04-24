import os
from dotenv import load_dotenv
from supabase import create_client
from google import genai
from google.genai import types

load_dotenv()

sb     = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

EMBED_MODEL = "models/gemini-embedding-001"
EMBED_DIMS  = 768


def embed_query(query_text: str) -> list:
    result = client.models.embed_content(
        model=EMBED_MODEL,
        contents=query_text,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=EMBED_DIMS
        )
    )
    return result.embeddings[0].values


def _vector_search(query_vector: list, top_k: int, threshold: float) -> list[dict]:
    result = sb.rpc("search_documents_vector", {
        "query_embedding"     : query_vector,
        "match_count"         : top_k,
        "similarity_threshold": threshold
    }).execute()
    return result.data or []


def _fts_search(query_text: str, top_k: int) -> list[dict]:
    try:
        result = sb.rpc("search_documents_fts", {
            "search_query": query_text,
            "match_count" : top_k
        }).execute()
        data = result.data or []
        if data:
            print(f"     [FTS] {len(data)} hasil ditemukan")
        return data
    except Exception as e:
        print(f"     [FTS ERROR] {e}")
        return []


def _extract_keywords(query_text: str) -> str:
    """Ekstrak kata kunci penting tanpa membuang kata krusial hukum."""
    stop_words = {
        'apa', 'siapa', 'bagaimana', 'berapa', 'dimana', 'kapan', 'mengapa',
        'yang', 'dan', 'atau', 'dengan', 'dalam', 'untuk', 'pada', 'ini',
        'what', 'who', 'how', 'where', 'when', 'why', 'is', 'are', 'the',
        'a', 'an', 'of', 'in', 'for', 'on', 'with', 'this', 'that', 'if',
        'there', 'between', 'about',
        'buatkan', 'draft', 'buat', 'jelaskan', 'sebutkan'
    }
    words    = query_text.lower().split()
    keywords = [w for w in words if w not in stop_words]
    return ' '.join(keywords[:10])  


def _reciprocal_rank_fusion(lists: list[list], top_k: int, k: int = 60) -> list[dict]:
    scores    = {}
    chunk_map = {}

    for ranked_list in lists:
        for rank, item in enumerate(ranked_list):
            cid              = str(item['id'])
            scores[cid]      = scores.get(cid, 0) + 1 / (k + rank + 1)
            chunk_map[cid]   = item

    sorted_ids = sorted(scores, key=lambda x: scores[x], reverse=True)
    result     = []
    for cid in sorted_ids[:top_k]:
        item               = chunk_map[cid].copy()
        item['similarity'] = round(scores[cid], 4)
        result.append(item)

    return result


def retrieve(
    query_text: str,
    top_k     : int   = 6,
    threshold : float = 0.3,
    use_hybrid: bool  = True
) -> list[dict]:
    """
    Hybrid retrieval: vector search + full-text search digabung dengan RRF.
    """
    query_vector   = embed_query(query_text)
    vector_results = _vector_search(query_vector, top_k, threshold)

    if not use_hybrid:
        return vector_results

    keywords    = _extract_keywords(query_text)
    fts_results = _fts_search(keywords, top_k) if keywords else []

    if not fts_results:
        return vector_results

    merged = _reciprocal_rank_fusion([vector_results, fts_results], top_k=top_k)
    return merged


def print_results(query_text: str, results: list[dict]):
    print(f"\n{'='*55}")
    print(f"QUERY : {query_text}")
    print(f"HASIL : {len(results)} chunks ditemukan")
    print(f"{'='*55}")

    if not results:
        print("Tidak ada chunk relevan ditemukan.")
        return

    for i, r in enumerate(results, 1):
        print(f"\n[{i}] Score: {r['similarity']:.4f} | {r['doc_title']} — {r['section_label']}")
        print(f"     Tipe: {r['chunk_type']}")
        print(f"     Teks: {r['chunk_text'][:200]}...")