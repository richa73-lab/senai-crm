from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.connection import test_connection, SessionLocal
from core.rag_pipeline import seed_knowledge_base
from api.ingest import router as ingest_router
from api.threads import router as threads_router
from api.analytics import router as analytics_router
from api.rag import router as rag_router
from api.contacts import router as contacts_router
from api.agent_routes import router as agent_router
from api.intelligence import router as intelligence_router

app = FastAPI(title="SenAI CRM", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(ingest_router)
app.include_router(threads_router)
app.include_router(analytics_router)
app.include_router(rag_router)
app.include_router(contacts_router)
app.include_router(agent_router)
app.include_router(intelligence_router)

@app.on_event("startup")
def startup():
    test_connection()
    db = SessionLocal()
    seed_knowledge_base(db)
    db.close()

@app.get("/health")
def health():
    return {"status": "ok"}