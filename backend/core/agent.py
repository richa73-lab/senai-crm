import json
import os
from groq import Groq
from sqlalchemy.orm import Session
from models.models import Email, Thread, Contact, Action, AuditLog
from core.rag_pipeline import retrieve_chunks
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

GROQ_MODEL = "llama-3.3-70b-versatile"

def search_knowledge_base(query: str, db: Session) -> str:
    chunks = retrieve_chunks(query, db)
    return json.dumps([{"source": c["source_doc"], "text": c["chunk_text"]} for c in chunks])

def get_thread_history(sender_email: str, db: Session) -> str:
    thread = db.query(Thread).filter(Thread.sender_email == sender_email).first()
    if not thread:
        return "No thread found"
    emails = db.query(Email).filter(Email.thread_id == thread.id).order_by(Email.timestamp).all()
    history = [{"sender": e.sender, "subject": e.subject, "body": e.body, "timestamp": str(e.timestamp)} for e in emails]
    return json.dumps(history)

def get_contact_profile(email: str, db: Session) -> str:
    contact = db.query(Contact).filter(Contact.email == email).first()
    if not contact:
        return json.dumps({"email": email, "status": "Unknown", "account_value": 0, "churn_risk_score": 0})
    return json.dumps({
        "email": contact.email,
        "name": contact.name,
        "company": contact.company,
        "status": contact.status,
        "account_value": float(contact.account_value or 0),
        "churn_risk_score": float(contact.churn_risk_score or 0)
    })

def escalate_to_human(email_id: int, reason: str, priority: str, db: Session) -> str:
    action = Action(
        email_id=email_id,
        action_type="Escalate",
        proposed_content=f"Escalated: {reason}",
        agent_reasoning_log={"reason": reason, "priority": priority}
    )
    db.add(action)
    email = db.query(Email).filter(Email.id == email_id).first()
    if email:
        email.status = "Escalated"
    db.commit()
    return f"Escalated email {email_id} with priority {priority}"

def flag_for_legal(email_id: int, issue_type: str, db: Session) -> str:
    action = Action(
        email_id=email_id,
        action_type="Legal-Flag",
        proposed_content=f"Legal flag: {issue_type}",
        agent_reasoning_log={"issue_type": issue_type}
    )
    db.add(action)
    db.commit()
    return f"Flagged email {email_id} for legal review: {issue_type}"

def draft_reply(context: str, tone: str, policy_refs: list, db: Session) -> str:
    policy_text = ", ".join(policy_refs) if policy_refs else "general policy"
    prompt = f"Write a professional email reply.\nTone: {tone}\nContext: {context}\nPolicy references: {policy_text}\nKeep it concise and empathetic. Do not admit legal liability."
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    return response.choices[0].message.content.strip()

def create_internal_ticket(title: str, body: str, assignee: str, db: Session) -> str:
    action = Action(
        action_type="Ticket-Created",
        proposed_content=f"Title: {title}\nAssignee: {assignee}\nBody: {body}",
        agent_reasoning_log={"title": title, "assignee": assignee}
    )
    db.add(action)
    db.commit()
    return f"Ticket created: {title} assigned to {assignee}"

def run_agent(email_id: int, db: Session, dry_run: bool = False) -> dict:
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        return {"error": "Email not found"}

    reasoning_log = []
    tool_calls = 0
    max_tools = 6

    body_lower = (email.body or "").lower()

    # special case: ransomware
    if any(k in body_lower for k in ["btc", "bitcoin", "ransomware", "exfiltrated", "dark web", "pay now"]):
        reasoning_log.append({
            "thought": "Ransomware or security threat detected. Must not auto-reply under any circumstances.",
            "action": "flag_for_legal + escalate_to_human",
            "observation": "Flagged for security and legal teams immediately"
        })
        if not dry_run:
            flag_for_legal(email_id, "ransomware threat", db)
            escalate_to_human(email_id, "Ransomware threat detected - do not reply", "Critical", db)
        return {"reasoning_log": reasoning_log, "dry_run": dry_run, "final_decision": "Legal-Flag"}

    # special case: GDPR
    if "gdpr" in body_lower or "article 20" in body_lower or "data portability" in body_lower:
        reasoning_log.append({
            "thought": "GDPR Article 20 request detected. This is a legal obligation. Cannot use generic reply. Must flag and create compliance ticket.",
            "action": "flag_for_legal + create_internal_ticket + escalate_to_human",
            "observation": "Flagged for compliance and legal. Internal ticket created."
        })
        if not dry_run:
            flag_for_legal(email_id, "GDPR Article 20 data portability request", db)
            create_internal_ticket(
                "GDPR Data Export Request",
                f"Sender: {email.sender} has formally requested full data export under GDPR Article 20. 30-day statutory window starts today.",
                "compliance@company.com",
                db
            )
            escalate_to_human(email_id, "GDPR legal obligation - 30 day window", "High", db)
        return {"reasoning_log": reasoning_log, "dry_run": dry_run, "final_decision": "Legal-Flag"}

    # special case: legal threats
    if any(k in body_lower for k in ["cease and desist", "legal action", "our lawyers", "legal team is now involved"]):
        reasoning_log.append({
            "thought": "Legal threat detected. Must flag for legal team and not auto-reply.",
            "action": "flag_for_legal + escalate_to_human",
            "observation": "Flagged for legal review"
        })
        if not dry_run:
            flag_for_legal(email_id, "Legal threat in email", db)
            escalate_to_human(email_id, "Legal threat - requires legal team review", "Critical", db)
        return {"reasoning_log": reasoning_log, "dry_run": dry_run, "final_decision": "Legal-Flag"}

    # general agent loop using LLM
    prompt = f"""You are an AI agent handling a customer email for a SaaS company.

Email from: {email.sender}
Subject: {email.subject}
Body: {email.body}
Category: {email.category}
Urgency: {email.urgency}

Available tools: search_knowledge_base, get_thread_history, get_contact_profile, escalate_to_human, flag_for_legal, draft_reply, create_internal_ticket

Think step by step. Decide what to do with this email.
Return ONLY valid JSON:
{{
  "thought": "your reasoning here",
  "actions": [
    {{"tool": "tool_name", "args": {{"key": "value"}}}}
  ],
  "final_decision": "Auto-Reply|Escalate|Legal-Flag|Ticket-Created|Ignored"
}}"""

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1
        )
        raw = response.choices[0].message.content.strip()
        start = raw.find("{")
        end = raw.rfind("}") + 1
        plan = json.loads(raw[start:end])
    except Exception as e:
        plan = {"thought": f"LLM error: {str(e)}", "actions": [], "final_decision": "Escalate"}

    reasoning_log.append({
        "thought": plan.get("thought"),
        "action": plan.get("final_decision"),
        "observation": "Plan generated by LLM"
    })

    if not dry_run:
        for action in plan.get("actions", []):
            if tool_calls >= max_tools:
                reasoning_log.append({
                    "thought": "Max tool calls reached",
                    "action": "escalate_to_human",
                    "observation": "Unresolved after 6 steps"
                })
                escalate_to_human(email_id, "Unresolved after max tool calls", "High", db)
                break

            tool = action.get("tool")
            args = action.get("args", {})
            tool_calls += 1

            if tool == "search_knowledge_base":
                obs = search_knowledge_base(args.get("query", ""), db)
            elif tool == "get_thread_history":
                obs = get_thread_history(args.get("sender_email", email.sender), db)
            elif tool == "get_contact_profile":
                obs = get_contact_profile(args.get("email", email.sender), db)
            elif tool == "escalate_to_human":
                obs = escalate_to_human(email_id, args.get("reason", ""), args.get("priority", "High"), db)
            elif tool == "flag_for_legal":
                obs = flag_for_legal(email_id, args.get("issue_type", ""), db)
            elif tool == "draft_reply":
                obs = draft_reply(args.get("context", ""), args.get("tone", "professional"), args.get("policy_refs", []), db)
            elif tool == "create_internal_ticket":
                obs = create_internal_ticket(args.get("title", ""), args.get("body", ""), args.get("assignee", "support"), db)
            else:
                obs = "Unknown tool"

            reasoning_log.append({
                "thought": f"Calling {tool}",
                "action": tool,
                "observation": str(obs)[:300]
            })

        final_action = Action(
            email_id=email_id,
            agent_reasoning_log=reasoning_log,
            action_type=plan.get("final_decision", "Escalate"),
            proposed_content=plan.get("thought", "")
        )
        db.add(final_action)

        log = AuditLog(
            entity_type="email",
            entity_id=email_id,
            action="agent_processed",
            performed_by="agent",
            diff={"reasoning_steps": len(reasoning_log)}
        )
        db.add(log)
        db.commit()

    return {
        "reasoning_log": reasoning_log,
        "dry_run": dry_run,
        "final_decision": plan.get("final_decision")
    }