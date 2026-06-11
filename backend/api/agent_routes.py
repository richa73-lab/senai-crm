from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db.connection import get_db
from models.models import Email, Action, AuditLog
from core.agent import run_agent

router = APIRouter()

@router.post("/agent/dry-run/{email_id}")
def agent_dry_run(email_id: int, db: Session = Depends(get_db)):
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": "Email not found",
            "details": None
        })
    result = run_agent(email_id, db, dry_run=True)
    return {
        "email_id": email_id,
        "dry_run": True,
        "reasoning_log": result.get("reasoning_log"),
        "final_decision": result.get("final_decision"),
        "note": "Dry run - no actions executed"
    }

@router.get("/api/status/{job_id}")
def get_job_status(job_id: int, db: Session = Depends(get_db)):
    email = db.query(Email).filter(Email.id == job_id).first()
    if not email:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": "Job not found",
            "details": None
        })
    actions = db.query(Action).filter(Action.email_id == job_id).all()
    return {
        "job_id": job_id,
        "message_id": email.message_id,
        "status": email.status,
        "category": email.category,
        "urgency": email.urgency,
        "requires_human": email.requires_human,
        "actions_taken": [a.action_type for a in actions]
    }

@router.get("/audit/{entity_type}/{entity_id}")
def get_audit(entity_type: str, entity_id: int, db: Session = Depends(get_db)):
    logs = db.query(AuditLog).filter(
        AuditLog.entity_type == entity_type,
        AuditLog.entity_id == entity_id
    ).order_by(AuditLog.timestamp).all()
    return {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "audit_trail": [
            {
                "id": log.id,
                "action": log.action,
                "performed_by": log.performed_by,
                "timestamp": str(log.timestamp),
                "diff": log.diff
            }
            for log in logs
        ]
    }

@router.patch("/drafts/{action_id}")
def edit_draft(action_id: int, db: Session = Depends(get_db)):
    action = db.query(Action).filter(Action.id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": "Draft not found",
            "details": None
        })
    return {"action_id": action_id, "proposed_content": action.proposed_content}

@router.post("/drafts/{action_id}/approve")
def approve_draft(action_id: int, db: Session = Depends(get_db)):
    action = db.query(Action).filter(Action.id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": "Draft not found",
            "details": None
        })
    from datetime import datetime
    action.is_approved = True
    action.executed_at = datetime.utcnow()
    if action.email_id:
        email = db.query(Email).filter(Email.id == action.email_id).first()
        if email:
            email.status = "Replied"
    log = AuditLog(
        entity_type="action",
        entity_id=action_id,
        action="draft_approved",
        performed_by="human",
        diff={"approved": True}
    )
    db.add(log)
    db.commit()
    return {"action_id": action_id, "approved": True, "status": "sent"}