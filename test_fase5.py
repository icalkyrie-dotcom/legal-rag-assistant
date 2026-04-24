# test_fase5.py
from query.engine import query, print_response

# ── MODE: RETRIEVAL ──────────────────────────────────
print("\n\n>>> [RETRIEVAL] Pertanyaan faktual")
result = query(
    "Siapa saja direksi dan komisaris PT Neusoft beserta jabatannya? Zhang Liang Zhang Long Aris Munandar Wu Min",
    mode="retrieval",
    top_k=8,
    threshold=0.25
)
print_response(result)

print("\n\n>>> [RETRIEVAL] Pertanyaan English")
result = query(
    "What is the arbitration mechanism dispute resolution CIETAC Beijing shareholders",
    mode="retrieval",
    top_k=8,
    threshold=0.25
)
print_response(result)

# ── MODE: REVIEW ─────────────────────────────────────
print("\n\n>>> [REVIEW] Review klausul arbitrase")
result = query(
    "Review klausul penyelesaian sengketa arbitrase CIETAC Beijing Pasal 11",
    mode="review",
    top_k=8,
    threshold=0.25
)
print_response(result)

print("\n\n>>> [REVIEW] Review struktur kepemilikan")
result = query(
    "Review struktur kepemilikan saham perusahaan ini. Apakah ada ketidakseimbangan yang perlu diperhatikan?",
    mode="review"
)
print_response(result)

# ── MODE: DRAFTING ───────────────────────────────────
print("\n\n>>> [DRAFTING] Draft klausul baru")
result = query(
    "Buat draft pasal voting keputusan rapat direksi berdasarkan Pasal 7",
    mode="drafting",
    top_k=8,
    threshold=0.2
)
print_response(result)