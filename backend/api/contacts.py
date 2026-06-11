from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from db.connection import get_db
from models.models import Contact, Email, Thread

router = APIRouter()

class StatusUpdate(BaseModel):
    status: str

@router.get("/contacts/{email}")
def get_contact(email: str, db: Session = Depends(get_db)):
    contact = db.query(Contact).filter(Contact.email == email).first()
    if not contact:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": f"Contact {email} not found",
            "details": None
        })
    threads = db.query(Thread).filter(Thread.sender_email == email).all()
    open_threads = [t for t in threads if t.status == "Open"]
    recent_emails = db.query(Email).filter(
        Email.sender == email
    ).order_by(Email.timestamp.desc()).limit(5).all()

    # simple churn risk based on sentiment
    scores = [float(e.sentiment_score) for e in recent_emails if e.sentiment_score]
    avg_sentiment = sum(scores) / len(scores) if scores else 0
    churn_risk = max(0, min(1, ((-avg_sentiment + 1) / 2)))

    return {
        "email": contact.email,
        "name": contact.name,
        "company": contact.company,
        "status": contact.status,
        "account_value": float(contact.account_value or 0),
        "churn_risk_score": round(churn_risk, 2),
        "created_at": str(contact.created_at),
        "last_contact_at": str(contact.last_contact_at),
        "open_threads": len(open_threads),
        "total_threads": len(threads),
        "recent_emails": [
            {
                "message_id": e.message_id,
                "subject": e.subject,
                "timestamp": str(e.timestamp),
                "sentiment_score": float(e.sentiment_score) if e.sentiment_score else None,
                "category": e.category,
                "urgency": e.urgency
            }
            for e in recent_emails
        ]
    }

@router.patch("/contacts/{email}/status")
def update_contact_status(email: str, body: StatusUpdate, db: Session = Depends(get_db)):
    valid = ["VIP", "Blocked", "Active", "Churned"]
    if body.status not in valid:
        raise HTTPException(status_code=400, detail={
            "error_code": "INVALID_STATUS",
            "message": f"Status must be one of {valid}",
            "details": None
        })
    contact = db.query(Contact).filter(Contact.email == email).first()
    if not contact:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": f"Contact {email} not found",
            "details": None
        })
    contact.status = body.status
    db.commit()
    return {"email": email, "status": body.status, "updated": True}