# Company-Smart Mock Interview Coach + Agentic RAG Chatbot

## Features
1. **Steps 1–6 (Existing Multi-Agent Mock Interview Coach):**
   - Student Profile & Role Match with **two independent checkboxes on Page 1**:
     - `Include CMRIT PTQB Bank`
     - `Include Web Search (GFG / LeetCode / Live)`
   - Company Prep Vault (including CMRIT PTQB & Web Experiences tab)
   - Voice / Text Mock Interview + Follow-up Evaluation
   - Coaching Report, Concept Revision Plan, and Progress & Archive Insights
2. **Step 7 (`7 · Agentic RAG Doc Chatbot` — Faculty Assignment Module):**
   - Ingests **PDF** (PyMuPDF / pdfplumber), **TXT**, and **XLSX** files (including automatic loading from the `ptqb/` directory).
   - Stores embeddings in **ChromaDB** using `all-MiniLM-L6-v2` (with automatic TF-IDF fallback if offline).
   - Dispatches queries via an **Agentic Router** across:
     - **Retrieval Agent**
     - **Categorization Agent**
     - **MCQ Generator Agent**

## Run Instructions
```bash
pip install -r requirements.txt
python -m streamlit run app.py
```
