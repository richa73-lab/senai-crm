import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def classify_email(email: dict, thread_history: list, rag_chunks: list) -> dict:
    thread_text = "\n---\n".join([
        f"From: {e['sender']}\nSubject: {e['subject']}\nBody: {e['body']}"
        for e in thread_history
    ])

    rag_text = "\n---\n".join([
        f"[{c['source_doc']}]: {c['chunk_text']}"
        for c in rag_chunks
    ])

    prompt = f"""
You are an AI email triage assistant for a SaaS company.

THREAD HISTORY:
{thread_text}

CURRENT EMAIL:
From: {email['sender']}
Subject: {email['subject']}
Body: {email['body']}

RELEVANT POLICY CONTEXT:
{rag_text}

Classify this email and return ONLY valid JSON with this exact structure:
{{
  "category": "Complaint|Inquiry|Bug Report|Feature Request|Compliance|Legal|Billing|Spam|Internal|Other",
  "sentiment": "Positive|Neutral|Negative|Mixed",
  "sentiment_score": 0.0,
  "urgency": "Critical|High|Medium|Low",
  "requires_human": true,
  "escalation_reason": null,
  "suggested_reply": null,
  "confidence": 0.0,
  "detected_entities": {{
    "order_ids": [],
    "ticket_ids": [],
    "monetary_amounts": [],
    "deadlines": [],
    "products_mentioned": []
  }},
  "policy_refs": []
}}

Rules:
- sentiment_score: -1.0 (very negative) to 1.0 (very positive)
- confidence below 0.70 means requires_human must be true
- Legal threats, ransomware, GDPR requests always require_human
- Never suggest auto-reply for Critical urgency
- policy_refs: list which policy docs informed this classification
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1
    )

    raw = response.choices[0].message.content.strip()

    try:
        # extract JSON if model adds extra text
        start = raw.find("{")
        end = raw.rfind("}") + 1
        return json.loads(raw[start:end])
    except Exception:
        # fallback if JSON parse fails
        return {
            "category": "Other",
            "sentiment": "Neutral",
            "sentiment_score": 0.0,
            "urgency": "Medium",
            "requires_human": True,
            "escalation_reason": "LLM parse error - manual review needed",
            "suggested_reply": None,
            "confidence": 0.0,
            "detected_entities": {
                "order_ids": [], "ticket_ids": [],
                "monetary_amounts": [], "deadlines": [],
                "products_mentioned": []
            },
            "policy_refs": []
        }