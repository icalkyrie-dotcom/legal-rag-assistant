# Legal RAG Assistant ⚖️

A high-precision Retrieval-Augmented Generation (RAG) system engineered specifically for Indonesian legal documents, contracts, and deeds. 

Unlike standard RAG implementations, this system employs **Dynamic Prompting** and **Reciprocal Rank Fusion (RRF)** to differentiate between factual extraction, risk auditing, and legal drafting—effectively eliminating LLM hallucination in critical legal contexts.

## 🚀 Key Capabilities

- **Automated Contract Review:** Acts as a senior legal auditor to identify non-standard clauses, highlighting risks (⚠️), standards (✅), and ambiguities (📝).

**[Proof of Work: Contract Risk Analysis]**
(<img width="1916" height="870" alt="Screenshot 2026-04-23 160737" src="https://github.com/user-attachments/assets/44f27499-5831-49c9-94dc-d7beb28a1d97" />)

- **Contextual Drafting:** Generates new legal clauses based on existing document frameworks and strict legal language rules.

**[Proof of Work: Automated Clause Drafting]**
(<img width="1914" height="868" alt="Screenshot 2026-04-23 160747" src="https://github.com/user-attachments/assets/6ecd73a6-4aa1-4bc8-9d9f-528c86f8896a" />)

## 🧠 System Architecture
1. **Ingestion Pipeline:** Custom chunking logic optimized for legal articles (*Pasal*).
2. **Vector Store:** Supabase (PostgreSQL + pgvector).
3. **Embedding Model:** Google Gemini Embedding (`models/gemini-embedding-001`).
4. **Generation Model:** Google Gemma-3-4b-it via dynamic temperature control.
5. **Interface:** Streamlit.

## 🛠️ Local Setup Protocol
1. Clone the repository: `git clone https://github.com/icalkyrie-dotcom/legal-rag-assistant.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Configure `.env` with Supabase and Gemini credentials.
4. Run: `streamlit run app.py`
