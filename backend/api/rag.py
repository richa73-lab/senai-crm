from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from db.connection import get_db
from core.rag_pipeline import retrieve_chunks

router = APIRouter()

@router.get("/rag/search")
def rag_search(q: str = Query(...), db: Session = Depends(get_db)):
    if not q:
        return {"error_code": "MISSING_QUERY", "message": "q parameter required", "details": None}
    chunks = retrieve_chunks(q, db, top_k=3)
    return {
        "query": q,
        "results": [
            {
                "id": c["id"],
                "source_doc": c["source_doc"],
                "chunk_text": c["chunk_text"],
                "similarity_score": round(c["similarity"], 4)
            }
            for c in chunks
        ]
    }