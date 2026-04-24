from ingestion.pipeline import ingest_document

dokumen = [
    {
        "file_path": "data/neusoft_deed_id.pdf",
        "title"    : "Akta Neusoft (Indonesia)",
        "doc_type" : "akta",
        "metadata" : {"bahasa": "indonesia", "perusahaan": "Neusoft"}
    },
    {
        "file_path": "data/neusoft_deed_en.pdf",
        "title"    : "Akta Neusoft (English)",
        "doc_type" : "akta",
        "metadata" : {"bahasa": "english", "perusahaan": "Neusoft"}
    },
]

for doc in dokumen:
    hasil = ingest_document(**doc)
    print(f"→ Document ID: {hasil}\n")