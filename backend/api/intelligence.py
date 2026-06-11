from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.connection import get_db
from models.models import WebIntelligenceCache
from datetime import datetime

router = APIRouter()

@router.get("/intelligence/reputation")
def get_reputation(db: Session = Depends(get_db)):
    cache = db.query(WebIntelligenceCache).filter(
        WebIntelligenceCache.expires_at > datetime.utcnow()
    ).order_by(WebIntelligenceCache.scraped_at.desc()).first()

    if not cache:
        return {
            "status": "no_data",
            "message": "No recent web intelligence available",
            "data": None
        }
    return {
        "status": "ok",
        "source_url": cache.source_url,
        "target_entity": cache.target_entity,
        "scraped_at": str(cache.scraped_at),
        "expires_at": str(cache.expires_at),
        "data": cache.scraped_data
    }