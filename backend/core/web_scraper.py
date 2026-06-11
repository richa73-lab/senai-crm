import httpx
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models.models import WebIntelligenceCache
import json

CACHE_HOURS = 6

def check_cache(target: str, db: Session):
    cached = db.query(WebIntelligenceCache).filter(
        WebIntelligenceCache.target_entity == target,
        WebIntelligenceCache.expires_at > datetime.utcnow()
    ).first()
    return cached

def save_cache(target: str, url: str, data: dict, db: Session):
    existing = db.query(WebIntelligenceCache).filter(
        WebIntelligenceCache.target_entity == target
    ).first()
    if existing:
        existing.scraped_data = data
        existing.scraped_at = datetime.utcnow()
        existing.expires_at = datetime.utcnow() + timedelta(hours=CACHE_HOURS)
    else:
        cache = WebIntelligenceCache(
            source_url=url,
            target_entity=target,
            scraped_data=data,
            scraped_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=CACHE_HOURS)
        )
        db.add(cache)
    db.commit()

def get_public_sentiment(company_name: str, db: Session) -> dict:
    cached = check_cache(company_name, db)
    if cached:
        return {"source": "cache", "data": cached.scraped_data}

    # mock response - in production would scrape G2/Trustpilot
    mock_data = {
        "company": company_name,
        "g2_rating": 4.2,
        "trustpilot_rating": 3.8,
        "review_count": 847,
        "common_complaints": [
            "slow support response times",
            "dashboard performance issues",
            "billing confusion"
        ],
        "recent_trend": "declining",
        "scraped_at": datetime.utcnow().isoformat(),
        "note": "Mock data - production would scrape G2/Trustpilot"
    }

    save_cache(company_name, "https://www.g2.com", mock_data, db)
    return {"source": "fresh", "data": mock_data}

def should_trigger_scrape(email_body: str, sentiment_score: float, category: str) -> bool:
    trigger_keywords = ["review", "trustpilot", "g2", "twitter", "post publicly", "capterra"]
    body_lower = email_body.lower() if email_body else ""
    if any(k in body_lower for k in trigger_keywords):
        return True
    if sentiment_score and sentiment_score < -0.6:
        return True
    if category in ["Complaint"] :
        return True
    return False