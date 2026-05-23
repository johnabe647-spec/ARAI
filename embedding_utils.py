# embedding_utils.py
import os
import pickle
import hashlib
import numpy as np
from pathlib import Path

# Try to load sentence-transformers (free, local)
try:
    from sentence_transformers import SentenceTransformer
    EMBEDDING_AVAILABLE = True
except ImportError:
    EMBEDDING_AVAILABLE = False

CACHE_DIR = Path(".cache/embeddings")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

class LocalRAG:
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        if not EMBEDDING_AVAILABLE:
            self.model = None
            return
        self.model = SentenceTransformer(model_name)
        self.documents = []
        self.embeddings = None
        self._load_cache()

    def _load_cache(self):
        cache_file = CACHE_DIR / "rag_docs.pkl"
        if cache_file.exists():
            with open(cache_file, "rb") as f:
                data = pickle.load(f)
                self.documents = data.get("docs", [])
                self.embeddings = data.get("embeddings", None)

    def _save_cache(self):
        with open(CACHE_DIR / "rag_docs.pkl", "wb") as f:
            pickle.dump({"docs": self.documents, "embeddings": self.embeddings}, f)

    def add_document(self, text, metadata=None):
        if not self.model:
            return
        self.documents.append({"text": text, "metadata": metadata or {}})
        # Recompute embeddings (simple – for small doc sets)
        texts = [d["text"] for d in self.documents]
        self.embeddings = self.model.encode(texts)
        self._save_cache()

    def retrieve(self, query, top_k=3):
        if not self.model or not self.documents:
            return []
        q_emb = self.model.encode([query])[0]
        scores = np.dot(self.embeddings, q_emb) / (np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(q_emb))
        top_indices = np.argsort(scores)[-top_k:][::-1]
        return [self.documents[i] for i in top_indices if scores[i] > 0.5]

# Singleton for reuse
_rag_instance = None

def get_rag():
    global _rag_instance
    if _rag_instance is None:
        _rag_instance = LocalRAG()
    return _rag_instance
