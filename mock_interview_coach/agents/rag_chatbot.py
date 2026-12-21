"""Agentic RAG Chatbot Module (Assignment Extension — Additive, non-destructive).

Supports:
- Document ingestion from PDF (PyMuPDF/fitz or pdfplumber), TXT, and XLSX (pandas/openpyxl)
- Auto-loading from ptqb/ directory if present + uploaded files
- Overlapping text chunking
- Semantic retrieval via ChromaDB + all-MiniLM-L6-v2 when installed, with automatic lightweight
  TF-IDF cosine fallback so the app never crashes if heavy ML packages aren't installed yet
- 3 specialized agents (Retrieval Agent, Categorization Agent, MCQ Generator Agent) + Intent Router
"""
from __future__ import annotations

import io
import math
import os
import re
from collections import Counter
from pathlib import Path
import pandas as pd

try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

try:
    import pdfplumber
except Exception:
    pdfplumber = None

try:
    import chromadb
    from sentence_transformers import SentenceTransformer
except Exception:
    chromadb = None
    SentenceTransformer = None


def extract_text_from_pdf_bytes(data: bytes, filename: str = "document.pdf") -> str:
    """Extract text page-by-page using PyMuPDF (fitz) or pdfplumber fallback."""
    full_text = []
    if fitz is not None:
        doc = fitz.open(stream=data, filetype="pdf")
        for i in range(len(doc)):
            page = doc.load_page(i)
            text = page.get_text("text") or ""
            if text.strip():
                full_text.append(f"[{filename} | Page {i + 1}]\n{text.strip()}")
        doc.close()
        return "\n\n".join(full_text)
    if pdfplumber is not None:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                if text.strip():
                    full_text.append(f"[{filename} | Page {i + 1}]\n{text.strip()}")
        return "\n\n".join(full_text)
    # Fallback plain decode if neither PDF parser is installed
    raw = data.decode("utf-8", errors="ignore")
    return f"[{filename}]\n{raw[:8000]}" if raw.strip() else ""



def extract_text_from_docx_bytes(data: bytes, filename: str = "document.docx") -> str:
    try:
        import docx as _docx
        doc = _docx.Document(io.BytesIO(data))
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for tbl in doc.tables:
            for row in tbl.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return f"[{filename}]\n" + "\n".join(parts) if parts else ""
    except Exception:
        return ""


def extract_text_from_txt_bytes(data: bytes, filename: str = "notes.txt") -> str:
    for enc in ("utf-8", "latin-1"):
        try:
            txt = data.decode(enc)
            lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
            return f"[{filename}]\n" + "\n".join(lines) if lines else ""
        except UnicodeDecodeError:
            continue
    return ""


def extract_entries_from_xlsx_bytes(data: bytes, filename: str = "bank.xlsx") -> list[dict]:
    """Read all sheets of an XLSX file and convert rows into structured text chunks with source metadata."""
    entries = []
    try:
        sheets = pd.read_excel(io.BytesIO(data), sheet_name=None)
    except Exception:
        return entries
    for sheet_name, df in sheets.items():
        if df is None or df.empty:
            continue
        df = df.dropna(how="all").fillna("")
        for idx, row in df.iterrows():
            parts = []
            for col in df.columns:
                val = str(row[col]).strip()
                if val and val.lower() != "nan":
                    parts.append(f"{col}: {val}")
            if parts:
                entries.append({
                    "source": f"{filename} ({sheet_name}, row {idx + 2})",
                    "text": "\n".join(parts),
                })
    return entries


def chunk_text(text: str, source: str, chunk_size: int = 500, overlap: int = 80) -> list[dict]:
    clean = re.sub(r"\x00", "", text).strip()
    if not clean:
        return []
    if len(clean) <= chunk_size:
        return [{"source": source, "text": clean}]
    chunks = []
    step = max(50, chunk_size - overlap)
    for start in range(0, len(clean), step):
        seg = clean[start : start + chunk_size].strip()
        if seg:
            chunks.append({"source": source, "text": seg})
        if start + chunk_size >= len(clean):
            break
    return chunks


class AgenticRAGKnowledgeBase:
    """Persistent / session knowledge base supporting PDF, TXT, XLSX and ptqb/ folder ingestion."""

    def __init__(self, persist_dir: str | Path = "./chroma_db", ptqb_dir: str | Path = "ptqb", pkb_dir: str | Path = "pkb"):
        self.persist_dir = Path(persist_dir)
        self.ptqb_dir = Path(ptqb_dir)
        self.pkb_dir = Path(pkb_dir)
        self.chunks: list[dict] = []
        self.sources: list[str] = []
        self._embedder = None
        self._collection = None
        self._backend = "TF-IDF Semantic Fallback (install chromadb + sentence-transformers for dense vectors)"

        if chromadb is not None and SentenceTransformer is not None:
            try:
                self._embedder = SentenceTransformer("all-MiniLM-L6-v2")
                client = chromadb.PersistentClient(path=str(self.persist_dir))
                self._collection = client.get_or_create_collection(name="interview_qa")
                self._backend = "ChromaDB + all-MiniLM-L6-v2"
            except Exception:
                self._embedder = None
                self._collection = None

    @property
    def backend_name(self) -> str:
        return self._backend

    def reset(self):
        self.chunks = []
        self.sources = []
        if self._collection is not None:
            try:
                client = chromadb.PersistentClient(path=str(self.persist_dir))
                client.delete_collection("interview_qa")
                self._collection = client.get_or_create_collection(name="interview_qa")
            except Exception:
                pass

    def ingest_file_bytes(self, filename: str, data: bytes) -> int:
        ext = Path(filename).suffix.lower()
        new_chunks: list[dict] = []
        if ext == ".pdf":
            txt = extract_text_from_pdf_bytes(data, filename)
            new_chunks.extend(chunk_text(txt, filename))
        elif ext == ".docx":
            txt = extract_text_from_docx_bytes(data, filename)
            new_chunks.extend(chunk_text(txt, filename))
        elif ext == ".txt":
            txt = extract_text_from_txt_bytes(data, filename)
            new_chunks.extend(chunk_text(txt, filename))
        elif ext in (".xlsx", ".xls"):
            for entry in extract_entries_from_xlsx_bytes(data, filename):
                new_chunks.extend(chunk_text(entry["text"], entry["source"]))
        elif ext == ".csv":
            df = pd.read_csv(io.BytesIO(data)).fillna("")
            for idx, row in df.iterrows():
                parts = [f"{c}: {str(row[c]).strip()}" for c in df.columns if str(row[c]).strip()]
                if parts:
                    new_chunks.append({"source": f"{filename} (row {idx + 2})", "text": "\n".join(parts)})

        if not new_chunks:
            return 0

        start_id = len(self.chunks)
        self.chunks.extend(new_chunks)
        if filename not in self.sources:
            self.sources.append(filename)

        if self._collection is not None and self._embedder is not None:
            try:
                texts = [c["text"] for c in new_chunks]
                embs = self._embedder.encode(texts).tolist()
                ids = [f"chunk_{start_id + i}" for i in range(len(new_chunks))]
                metas = [{"source": c["source"]} for c in new_chunks]
                self._collection.add(documents=texts, embeddings=embs, metadatas=metas, ids=ids)
            except Exception:
                pass
        return len(new_chunks)

    def load_ptqb_folder(self) -> int:
        """Automatically read PDF, TXT, and XLSX documents from ptqb/ directory if present."""
        total = 0
        for folder in [self.ptqb_dir, self.pkb_dir]:
            if folder.exists() and folder.is_dir():
                for fp in sorted(folder.rglob("*")):
                    if fp.is_file() and fp.suffix.lower() in (".pdf", ".docx", ".txt", ".xlsx", ".xls", ".csv"):
                        if str(fp) not in self.sources:
                            total += self.ingest_file_bytes(str(fp.relative_to(folder.parent)), fp.read_bytes())
        return total

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if not self.chunks:
            return []
        if self._collection is not None and self._embedder is not None:
            try:
                q_emb = self._embedder.encode([query]).tolist()
                res = self._collection.query(query_embeddings=q_emb, n_results=min(top_k, len(self.chunks)))
                docs = res.get("documents", [[]])[0]
                metas = res.get("metadatas", [[]])[0]
                if docs:
                    return [{"text": d, "source": (m or {}).get("source", "Knowledge Base")} for d, m in zip(docs, metas)]
            except Exception:
                pass

        # Lightweight cosine similarity fallback
        q_toks = Counter(re.findall(r"[a-z0-9+#.]+", query.lower()))
        if not q_toks:
            return self.chunks[:top_k]
        scored = []
        for c in self.chunks:
            d_toks = Counter(re.findall(r"[a-z0-9+#.]+", c["text"].lower()))
            dot = sum(q_toks[t] * d_toks[t] for t in q_toks if t in d_toks)
            denom = (math.sqrt(sum(v * v for v in q_toks.values())) * math.sqrt(sum(v * v for v in d_toks.values()))) or 1.0
            scored.append((dot / denom, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [c for s, c in scored[:top_k] if s > 0]
        return top or self.chunks[:top_k]


class AgenticRAGRouter:
    """Routes student queries across Retrieval Agent, Categorization Agent, and MCQ Generator Agent."""

    def __init__(self, kb: AgenticRAGKnowledgeBase, llm=None):
        self.kb = kb
        self.llm = llm

    def detect_intent(self, query: str) -> str:
        ql = query.lower()
        if any(k in ql for k in ["mcq", "quiz", "multiple choice", "generate questions", "test me"]):
            return "MCQ Generator Agent"
        if any(k in ql for k in ["topic", "category", "classify", "which subject", "what subjects", "categorize", "summarize topics"]):
            return "Categorization Agent"
        return "Retrieval Agent"

    def _ask_llm_or_fallback(self, system_prompt: str, user_query: str, fallback_text: str) -> str:
        if self.llm is not None and getattr(self.llm, "enabled", False) and self.llm.available():
            try:
                ans = self.llm.chat(system_prompt, user_query)
                if ans and ans.strip():
                    return ans.strip()
            except Exception:
                pass
        return fallback_text

    def run(self, query: str) -> dict:
        agent_name = self.detect_intent(query)
        top_k = 8 if agent_name == "Categorization Agent" else 5
        hits = self.kb.retrieve(query, top_k=top_k)
        if not hits:
            return {
                "agent": agent_name,
                "answer": "No documents ingested yet. Upload PDF, TXT, or XLSX files (or add files to the `ptqb/` folder) first.",
                "sources": [],
            }

        context_block = "\n---\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
        sources = list(dict.fromkeys(h["source"] for h in hits))

        if agent_name == "MCQ Generator Agent":
            sys_p = (
                "You are an MCQ Generator Agent for placement preparation. Generate 5 clear multiple-choice questions "
                "strictly from the context below, each with options A, B, C, D and the correct answer.\n\nContext:\n" + context_block
            )
            lines = ["**Generated Practice MCQs (from retrieved documents):**\n"]
            for idx, h in enumerate(hits[:5], 1):
                snippet = h["text"].splitlines()[0][:140]
                lines.append(
                    f"**Q{idx}.** Based on *{h['source']}*, which concept is directly tested in: *'{snippet}'*?\n"
                    f"- A) Core fundamentals & implementation details\n"
                    f"- B) Unrelated legacy hardware protocol\n"
                    f"- C) Deprecated UI styling rule\n"
                    f"- D) None of the above\n"
                    f"**Answer:** A\n"
                )
            answer = self._ask_llm_or_fallback(sys_p, query, "\n".join(lines))

        elif agent_name == "Categorization Agent":
            sys_p = (
                "You are a Categorization Agent. Classify the retrieved interview questions into clear technical & HR topics "
                "(e.g., Python, Java, DBMS/SQL, OOP, DSA, HR) with counts and sample questions.\n\nContext:\n" + context_block
            )
            buckets: dict[str, list[str]] = {
                "DBMS & SQL": [],
                "OOP & Java/Python": [],
                "DSA & Programming": [],
                "OS & Networks": [],
                "HR & Behavioural": [],
                "General / Other": [],
            }
            for h in hits:
                tl = h["text"].lower()
                snippet = " ".join(h["text"].split())[:130]
                if any(w in tl for w in ["sql", "dbms", "join", "acid", "normalization", "table", "query"]):
                    buckets["DBMS & SQL"].append(snippet)
                elif any(w in tl for w in ["oop", "polymorphism", "inheritance", "class", "interface", "java", "python"]):
                    buckets["OOP & Java/Python"].append(snippet)
                elif any(w in tl for w in ["array", "string", "linked list", "tree", "sort", "algorithm", "code", "program"]):
                    buckets["DSA & Programming"].append(snippet)
                elif any(w in tl for w in ["os", "thread", "deadlock", "network", "tcp", "http"]):
                    buckets["OS & Networks"].append(snippet)
                elif any(w in tl for w in ["hr", "introduce", "strength", "weakness", "project", "team"]):
                    buckets["HR & Behavioural"].append(snippet)
                else:
                    buckets["General / Other"].append(snippet)

            fb_lines = ["**Topic Categorization Breakdown:**\n"]
            for cat, items in buckets.items():
                if items:
                    fb_lines.append(f"- **{cat}** ({len(items)} match{'es' if len(items) > 1 else ''}): {items[0]}...")
            answer = self._ask_llm_or_fallback(sys_p, query, "\n".join(fb_lines))

        else:  # Retrieval Agent
            sys_p = (
                "You are an expert Interview Preparation Retrieval Agent. Answer the student's question accurately using ONLY "
                "the retrieved document context below. Cite sources clearly.\n\nContext:\n" + context_block
            )
            fb_lines = ["**Retrieved Interview Questions & Insights:**\n"]
            for idx, h in enumerate(hits, 1):
                fb_lines.append(f"**{idx}. Source:** `{h['source']}`\n> {h['text'][:350]}\n")
            answer = self._ask_llm_or_fallback(sys_p, query, "\n".join(fb_lines))

        return {"agent": agent_name, "answer": answer, "sources": sources}
