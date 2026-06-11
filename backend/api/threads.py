from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db.connection import get_db
from models.models import Email, Thread, Action, Contact

router = APIRouter()

@router.get("/threads/{contact_email}")
def get_thread(contact_email: str, db: Session = Depends(get_db)):
    contact = db.query(Contact).filter(Contact.email == contact_email).first()
    threads = db.query(Thread).filter(Thread.sender_email == contact_email).all()
    if not threads:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": f"No threads found for {contact_email}",
            "details": None
        })
    result = []
    for thread in threads:
        emails = db.query(Email).filter(Email.thread_id == thread.id).order_by(Email.timestamp).all()
        emails_data = []
        for email in emails:
            actions = db.query(Action).filter(Action.email_id == email.id).all()
            emails_data.append({
                "id": email.id,
                "message_id": email.message_id,
                "sender": email.sender,
                "subject": email.subject,
                "body": email.body,
                "timestamp": str(email.timestamp),
                "sentiment_score": float(email.sentiment_score) if email.sentiment_score else None,
                "category": email.category,
                "urgency": email.urgency,
                "requires_human": email.requires_human,
                "confidence": float(email.confidence) if email.confidence else None,
                "status": email.status,
                "raw_entities": email.raw_entities,
                "actions": [
                    {
                        "id": a.id,
                        "action_type": a.action_type,
                        "proposed_content": a.proposed_content,
                        "is_approved": a.is_approved,
                        "agent_reasoning_log": a.agent_reasoning_log
                    }
                    for a in actions
                ]
            })
        result.append({
            "thread_id": thread.thread_id,
            "subject": thread.subject,
            "status": thread.status,
            "first_seen_at": str(thread.first_seen_at),
            "last_updated_at": str(thread.last_updated_at),
            "emails": emails_data
        })
    return {
        "contact": {
            "email": contact.email if contact else contact_email,
            "name": contact.name if contact else None,
            "company": contact.company if contact else None,
            "status": contact.status if contact else "Unknown",
            "account_value": float(contact.account_value) if contact and contact.account_value else 0,
            "churn_risk_score": float(contact.churn_risk_score) if contact and contact.churn_risk_score else 0
        },
        "threads": result
    }

@router.post("/respond/{email_id}")
def respond_to_email(email_id: int, db: Session = Depends(get_db)):
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": "Email not found",
            "details": None
        })
    email.status = "Replied"
    db.commit()
    return {"status": "replied", "email_id": email_id}