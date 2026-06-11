from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from db.connection import get_db
from models.models import Email, Thread, Contact, AuditLog
from core.heuristics import run_heuristics
from core.rag_pipeline import retrieve_chunks
from core.llm_engine import classify_email
from core.agent import run_agent

router = APIRouter()

class EmailPayload(BaseModel):
    message_id: str
    sender: str
    subject: str
    body: str
    timestamp: str
    thread_id: str

@router.post("/api/ingest")
def ingest_email(payload: EmailPayload, db: Session = Depends(get_db)):
    # validate required fields
    if not payload.message_id or not payload.sender:
        raise HTTPException(status_code=400, detail={
            "error_code": "INVALID_PAYLOAD",
            "message": "message_id and sender are required",
            "details": None
        })

    # handle empty body
    body = payload.body.strip() if payload.body else ""
    if not body:
        body = "[empty body]"

    # truncate long body
    if len(body) > 10000:
        body = body[:10000] + "...[truncated]"

    # duplicate check
    existing = db.query(Email).filter(Email.message_id == payload.message_id).first()
    if existing:
        return {"status": "duplicate", "message_id": payload.message_id, "email_id": existing.id}

    # thread linking
    thread = db.query(Thread).filter(Thread.thread_id == payload.thread_id).first()
    if not thread:
        thread = Thread(
            thread_id=payload.thread_id,
            subject=payload.subject,
            sender_email=payload.sender,
            first_seen_at=datetime.utcnow()
        )
        db.add(thread)
        db.flush()

    thread.last_updated_at = datetime.utcnow()

    # parse timestamp
    try:
        ts = datetime.fromisoformat(payload.timestamp.replace("Z", "+00:00"))
    except Exception:
        ts = datetime.utcnow()

    # run heuristics
    heuristics = run_heuristics(payload.sender, payload.subject, body)

    # create email record
    email = Email(
        thread_id=thread.id,
        message_id=payload.message_id,
        sender=payload.sender,
        subject=payload.subject,
        body=body,
        timestamp=ts,
        urgency=heuristics["urgency"],
        status="Received"
    )
    db.add(email)
    db.flush()

    # upsert contact
    contact = db.query(Contact).filter(Contact.email == payload.sender).first()
    if not contact:
        contact = Contact(email=payload.sender, last_contact_at=datetime.utcnow())
        db.add(contact)
    else:
        contact.last_contact_at = datetime.utcnow()

    # audit log
    audit = AuditLog(
        entity_type="email",
        entity_id=email.id,
        action="ingested",
        performed_by="system",
        diff={"heuristics": heuristics}
    )
    db.add(audit)
    db.commit()

    # skip AI for spam and internal
    if heuristics["is_spam"]:
        email.category = "Spam"
        email.status = "Ignored"
        db.commit()
        return {"status": "spam", "email_id": email.id, "message_id": payload.message_id}

    if heuristics["is_internal"]:
        email.category = "Internal"
        email.status = "Ignored"
        db.commit()
        return {"status": "internal", "email_id": email.id, "message_id": payload.message_id}

    # get thread history for LLM context
    thread_emails = db.query(Email).filter(
        Email.thread_id == thread.id,
        Email.id != email.id
    ).order_by(Email.timestamp).all()

    history = [{"sender": e.sender, "subject": e.subject, "body": e.body} for e in thread_emails]

    # RAG retrieval
    rag_chunks = retrieve_chunks(f"{payload.subject} {body}", db)

    # LLM classification
    classification = classify_email(
        {"sender": payload.sender, "subject": payload.subject, "body": body},
        history,
        rag_chunks
    )

    # update email with classification
    email.category = classification.get("category")
    email.sentiment_score = classification.get("sentiment_score")
    email.urgency = classification.get("urgency", heuristics["urgency"])
    email.requires_human = classification.get("requires_human", False)
    email.confidence = classification.get("confidence")
    email.raw_entities = classification.get("detected_entities")
    email.status = "Processing"
    db.commit()

    # run agent
    agent_result = run_agent(email.id, db)

    return {
        "status": "processed",
        "email_id": email.id,
        "message_id": payload.message_id,
        "classification": classification,
        "agent_result": agent_result
    }