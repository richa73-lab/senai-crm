from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from db.connection import get_db
from models.models import Email, Action, Thread
from datetime import datetime, timedelta

router = APIRouter()

@router.get("/dashboard/stats")
def get_stats(db: Session = Depends(get_db)):
    total = db.query(Email).count()
    pending = db.query(Email).filter(Email.status == "Processing").count()
    replied = db.query(Email).filter(Email.status == "Replied").count()
    escalated = db.query(Email).filter(Email.status == "Escalated").count()
    critical = db.query(Email).filter(Email.urgency == "Critical").count()
    spam = db.query(Email).filter(Email.category == "Spam").count()
    needs_human = db.query(Email).filter(Email.requires_human == True).count()
    return {
        "total": total,
        "pending": pending,
        "replied": replied,
        "escalated": escalated,
        "critical": critical,
        "spam": spam,
        "needs_human": needs_human
    }

@router.get("/analytics/sentiment-trend")
def sentiment_trend(
    sender: str = Query(None),
    days: int = Query(30),
    db: Session = Depends(get_db)
):
    since = datetime.utcnow() - timedelta(days=days)
    query = db.query(Email).filter(
        Email.timestamp >= since,
        Email.sentiment_score != None
    )
    if sender:
        query = query.filter(Email.sender == sender)
    emails = query.order_by(Email.timestamp).all()

    # check for sentiment deterioration
    deterioration_alert = False
    if sender:
        scores = [float(e.sentiment_score) for e in emails if e.sentiment_score]
        if len(scores) >= 3:
            last_three = scores[-3:]
            if all(s < 0 for s in last_three):
                deterioration_alert = True

    return {
        "sender": sender,
        "days": days,
        "deterioration_alert": deterioration_alert,
        "data": [
            {
                "timestamp": str(e.timestamp),
                "sentiment_score": float(e.sentiment_score),
                "category": e.category,
                "sender": e.sender
            }
            for e in emails
        ]
    }

@router.get("/analytics/category-breakdown")
def category_breakdown(
    days: int = Query(30),
    db: Session = Depends(get_db)
):
    since = datetime.utcnow() - timedelta(days=days)
    results = db.query(
        Email.category,
        func.count(Email.id).label("count")
    ).filter(
        Email.timestamp >= since
    ).group_by(Email.category).all()
    return {
        "days": days,
        "breakdown": [
            {"category": r.category or "Unknown", "count": r.count}
            for r in results
        ]
    }