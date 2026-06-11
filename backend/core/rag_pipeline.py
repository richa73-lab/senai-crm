import os
import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session
from models.models import KnowledgeChunk

model = SentenceTransformer("all-MiniLM-L6-v2")

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> list:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks

def embed_and_store(source_doc: str, content: str, db: Session):
    chunks = chunk_text(content)
    for chunk in chunks:
        embedding = model.encode(chunk).tolist()
        kb_chunk = KnowledgeChunk(
            source_doc=source_doc,
            chunk_text=chunk,
            embedding=json.dumps(embedding)
        )
        db.add(kb_chunk)
    db.commit()

def cosine_similarity(a: list, b: list) -> float:
    a = np.array(a)
    b = np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

def retrieve_chunks(query: str, db: Session, top_k: int = 3) -> list:
    query_embedding = model.encode(query).tolist()
    all_chunks = db.query(KnowledgeChunk).all()
    scored = []
    for chunk in all_chunks:
        try:
            chunk_embedding = json.loads(chunk.embedding)
            score = cosine_similarity(query_embedding, chunk_embedding)
            scored.append({
                "id": chunk.id,
                "source_doc": chunk.source_doc,
                "chunk_text": chunk.chunk_text,
                "similarity": score
            })
        except Exception:
            continue
    scored.sort(key=lambda x: x["similarity"], reverse=True)
    return scored[:top_k]

def seed_knowledge_base(db: Session):
    existing = db.query(KnowledgeChunk).first()
    if existing:
        print("Knowledge base already seeded")
        return
    kb_dir = os.path.join(os.path.dirname(__file__), "../knowledge_base")
    for filename in os.listdir(kb_dir):
        if filename.endswith(".md"):
            filepath = os.path.join(kb_dir, filename)
            with open(filepath, "r") as f:
                content = f.read()
            embed_and_store(filename, content, db)
            print(f"Seeded: {filename}")
    print("Knowledge base seeding complete")