from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from db.connection import get_db
from models.models import WebIntelligenceCache
from core.web_scraper import get_public_sentiment
from datetime import datetime

router = APIRouter()

@router.get("/intelligence/reputation")
def get_reputation(company: str = Query(default="SenAI"), db: Session = Depends(get_db)):
    result = get_public_sentiment(company, db)
    return {
        "status": "ok",
        "source": result["source"],
        "data": result["data"]
    }