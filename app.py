import streamlit as st
import tempfile
import os
from pathlib import Path

from ingestion.pipeline import ingest_document
from query.engine import query

st.set_page_config(
    page_title="Legal RAG Assistant",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.main-header {
    font-size: 1.8rem;
    font-weight: 700;
    color: #1E293B;
    margin-bottom: 0.2rem;
}
.sub-header {
    font-size: 0.95rem;
    color: #64748B;
    margin-bottom: 1.5rem;
}
.mode-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.75rem;
    font-weight: 600;
    margin-bottom: 0.5rem;
}
.source-card {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 8px;
    font-size: 0.85rem;
}
.score-badge {
    color: #2563EB;
    font-weight: 600;
}
.stAlert { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "last_sources" not in st.session_state:
    st.session_state.last_sources = []
if "last_chunks" not in st.session_state:
    st.session_state.last_chunks = 0


with st.sidebar:
    st.markdown("## ⚖️ Legal RAG Assistant")
    st.markdown("---")

    st.markdown("### Mode")
    mode = st.radio(
        label="Pilih mode:",
        options=["retrieval", "review", "drafting"],
        format_func=lambda x: {
            "retrieval": "🔍 Document Search",
            "review"   : "📋 Contract Review",
            "drafting" : "✏️ Drafting"
        }[x],
        label_visibility="collapsed"
    )

    mode_desc = {
        "retrieval": "Cari informasi dari dokumen yang tersedia.",
        "review"   : "Review kontrak dan identifikasi risiko, klausul bermasalah, atau bagian yang perlu perhatian.",
        "drafting" : "Buat draft awal pasal/klausul berdasarkan dokumen referensi."
    }
    st.caption(mode_desc[mode])

    st.markdown("---")

    st.markdown("### Upload Dokumen")

    uploaded_file = st.file_uploader(
        "Upload PDF",
        type=["pdf"],
        label_visibility="collapsed"
    )

    if uploaded_file:
        col1, col2 = st.columns(2)
        with col1:
            doc_title = st.text_input("Judul", value=uploaded_file.name.replace(".pdf", ""))
        with col2:
            doc_type = st.selectbox("Tipe", ["akta", "kontrak", "perjanjian", "template"])

        if st.button("⬆️ Ingest Dokumen", use_container_width=True):
            with st.spinner("Memproses dokumen..."):
                try:
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                        tmp.write(uploaded_file.read())
                        tmp_path = tmp.name

                    doc_id = ingest_document(
                        file_path=tmp_path,
                        title=doc_title,
                        doc_type=doc_type,
                        metadata={"uploaded_via": "streamlit"}
                    )

                    os.unlink(tmp_path)

                    if doc_id:
                        st.success(f"✓ Dokumen berhasil diproses")
                        st.code(f"ID: {doc_id[:8]}...", language=None)
                    else:
                        st.warning("Dokumen sudah ada di database.")

                except Exception as e:
                    st.error(f"Gagal: {e}")

    st.markdown("---")

    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.last_sources = []
        st.session_state.last_chunks  = 0
        st.rerun()

    st.markdown("---")
    st.caption("Legal RAG Assistant v1.0\nDibuat dengan Supabase + Gemini")


st.markdown('<div class="main-header">⚖️ Legal RAG Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Sistem pencarian dan analisis dokumen hukum berbasis AI</div>', unsafe_allow_html=True)

col_chat, col_sources = st.columns([2, 1])

with col_chat:
    chat_container = st.container()
    with chat_container:
        if not st.session_state.chat_history:
            st.info("💡 Mulai dengan mengetik pertanyaan di bawah. Contoh:\n\n"
                   "- *Siapa pemegang saham PT Neusoft?*\n"
                   "- *Review klausul arbitrase dalam dokumen ini*\n"
                   "- *Buat draft pasal tentang mekanisme voting direksi*")
        else:
            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

    user_input = st.chat_input("Ketik pertanyaan atau input kontrak...")

    if user_input:
        st.session_state.chat_history.append({
            "role"   : "user",
            "content": user_input
        })

        with st.spinner("Mencari dokumen relevan dan menghasilkan jawaban..."):
            try:
                result = query(
                    user_query=user_input,
                    mode=mode,
                    top_k=6,
                    threshold=0.25
                )

                answer = result.get("answer", "Tidak ada jawaban.")
                sources = result.get("sources", [])
                chunks_used = result.get("chunks_used", 0)

                
                st.session_state.last_sources = sources
                st.session_state.last_chunks  = chunks_used

                
                st.session_state.chat_history.append({
                    "role"   : "assistant",
                    "content": answer
                })

            except Exception as e:
                error_msg = f"Error: {str(e)}"
                st.session_state.chat_history.append({
                    "role"   : "assistant",
                    "content": f"⚠️ {error_msg}"
                })

        st.rerun()

with col_sources:
    st.markdown("### 📎 Sumber Dokumen")

    if st.session_state.last_sources:
        st.caption(f"{st.session_state.last_chunks} chunks digunakan")

        for src in st.session_state.last_sources:
            score_pct = int(src['score'] * 100)
            score_color = "#16A34A" if score_pct >= 70 else "#D97706" if score_pct >= 50 else "#DC2626"

            st.markdown(f"""
<div class="source-card">
    <div style="font-weight:600;color:#1E293B;margin-bottom:4px">
        {src['document']}
    </div>
    <div style="color:#64748B;font-size:0.8rem;margin-bottom:4px">
        {src['section']}
    </div>
    <div style="display:flex;justify-content:space-between;align-items:center">
        <span style="background:#F1F5F9;padding:2px 8px;border-radius:10px;font-size:0.75rem;color:#475569">
            {src['type']}
        </span>
        <span style="color:{score_color};font-weight:600;font-size:0.85rem">
            {score_pct}%
        </span>
    </div>
</div>
""", unsafe_allow_html=True)

    else:
        st.caption("Sumber akan muncul setelah kamu mengajukan pertanyaan.")
        st.markdown("""
<div style="color:#94A3B8;font-size:0.85rem;margin-top:1rem">
Sistem akan menampilkan:<br>
• Nama dokumen sumber<br>
• Pasal/bagian yang relevan<br>
• Tipe konten<br>
• Similarity score
</div>
""", unsafe_allow_html=True)