# test_retriever.py

from query.retriever import retrieve, print_results

queries = [
    # Data yang confirmed ada di dokumen
    "Aris Munandar Zhang Liang penghadap akta",
    "modal dasar dua puluh miliar rupiah saham",
    "Neusoft Medical Systems pemegang saham investasi",
    "Zhang Liang Zhang Long Aris Munandar direksi komisaris Wu Min",
    "pembubaran likuidasi perseroan",
    "arbitrase CIETAC Beijing sengketa",
    # Versi English
    "authorized capital twenty billion rupiah shares",
    "board of directors chairman Zhang Liang",
]

for query in queries:
    results = retrieve(query, top_k=3, threshold=0.4)
    print_results(query, results)