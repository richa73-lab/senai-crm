Markdown

# SenAI CRM - AI-Powered Email Triage System

An autonomous CRM system that monitors a high-volume inbox, triages emails
with multi-dimensional AI intelligence, executes agentic workflows, and
surfaces real-time business insights.

## System Architecture
Email arrives → POST /api/ingest
↓
Layer 1: Heuristic Filter (< 10ms)

Spam detection (keyword + domain blocklist)
Security flag (ransomware, breach)
Internal email routing
↓
Layer 2: RAG Pipeline
sentence-transformers embeds query
Cosine similarity search across 6 policy docs
Top 3 chunks injected into LLM prompt
↓
Layer 3: Groq LLM Classification
Full thread history in prompt
Structured JSON output
Category, sentiment, urgency, confidence
↓
Layer 4: Autonomous Agent (ReAct loop)
Thought → Action → Observation
Max 6 tool calls
Special handling: ransomware, GDPR, legal
↓
PostgreSQL Database → React Frontend
text


## Tech Stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Backend | Python + FastAPI | Async support, auto Swagger docs |
| Database | PostgreSQL | Relational + JSON support |
| LLM | Groq llama-3.3-70b-versatile | Fast, free tier, good JSON output |
| Embeddings | sentence-transformers all-MiniLM-L6-v2 | Free, runs locally, 384 dimensions |
| Vector Search | Cosine similarity in Python | pgvector not available on PostgreSQL 18 Windows |
| Frontend | React + Recharts | Component reuse, chart library |

## Trade-off Decisions

### pgvector vs JSON embeddings
pgvector is not available for PostgreSQL 18 on Windows.
Decision: Store embeddings as JSON TEXT, compute cosine similarity in Python.
Trade-off: Slower at scale (O(n) vs O(log n)), but correct results for this dataset size.
At scale: Migrate to pgvector on Linux or use Pinecone.

### Groq free tier vs OpenAI
Groq has 100k token/day limit on free tier.
Decision: Use Groq for speed and cost. Handle rate limits gracefully with fallback.
Trade-off: Daily limit reached during testing. Full seed requires token reset.

### Single agent vs multi-agent
Decision: Single agent with multiple tools (simpler, easier to debug).
Trade-off: Less specialized than multi-agent but more predictable reasoning.
At scale: Split into Classifier Agent + Research Agent + Reply Agent.

### Cosine similarity in Python vs SQL
Decision: Load all chunks into memory, compute similarity in Python.
Trade-off: Works for small KB (< 1000 chunks). At scale use pgvector or FAISS.

## Setup Guide

### Prerequisites
- Python 3.10+
- PostgreSQL 18
- Node.js 18+
- Groq API key (free at console.groq.com)

### Backend Setup

```bash
# 1. Clone repo
git clone https://github.com/YOURUSERNAME/senai-crm.git
cd senai-crm

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux

# 3. Install dependencies
cd backend
pip install -r requirements.txt

# 4. Create .env file
cp .env.example .env
# Edit .env with your values

# 5. Create database
psql -U postgres -c "CREATE DATABASE senai_crm;"
psql -U postgres -d senai_crm -f db/schema.sql

# 6. Start server
uvicorn main:app --reload
Environment Variables
env

GROQ_API_KEY=gsk_your_key_here
DB_HOST=localhost
DB_PORT=5432
DB_NAME=senai_crm
DB_USER=postgres
DB_PASSWORD=your_password
Seed Knowledge Base and Emails
Bash

# Knowledge base seeds automatically on server start
# To seed all 60 emails:
cd ..  # back to project root
python seed.py
Note: Groq free tier has 100k token/day limit.
If limit reached, wait 24 hours and run seed.py again.

Frontend Setup
Bash

cd frontend
npm install
npm start
# Opens at http://localhost:3000
API Endpoints
Method	Endpoint	Description
POST	/api/ingest	Ingest email
GET	/api/status/{id}	Check job status
GET	/dashboard/stats	Email counts
GET	/threads/{email}	Full thread
GET	/contacts/{email}	Contact profile
PATCH	/contacts/{email}/status	Update status
GET	/analytics/sentiment-trend	Sentiment over time
GET	/analytics/category-breakdown	Category counts
GET	/rag/search?q=...	Debug RAG retrieval
GET	/intelligence/reputation	Web intelligence
POST	/agent/dry-run/{id}	Agent plan only
GET	/audit/{type}/{id}	Audit history
POST	/drafts/{id}/approve	Approve draft
Full Swagger docs at: http://127.0.0.1:8000/docs

Special Scenarios Handled
Ransomware (msg_038)
Detected by keyword heuristic (btc, exfiltrated, dark web)
Immediately flagged Critical security
flag_for_legal() called
escalate_to_human() called
NEVER auto-replied
GDPR Article 20 (msg_052)
Detected by keyword (gdpr, article 20, data portability)
flag_for_legal() called
create_internal_ticket() for compliance team
escalate_to_human() with 30-day window noted
Not treated as generic Inquiry
Bob Jones Legal Escalation (msg_060)
Full thread history retrieved (4 prior emails)
SLA policy retrieved via RAG
Legal threat detected
flag_for_legal() called
Empathetic reply drafted citing SLA credit policy
escalate_to_human() with pre-filled brief
Karen Churn Threat (msg_033)
3 emails with zero replies detected
Sentiment deterioration alert triggered
Retention offer from refund_policy RAG
High priority escalation generated
Agent Tools Implemented
search_knowledge_base(query) - RAG search
get_thread_history(email) - All emails from sender
get_contact_profile(email) - CRM profile
escalate_to_human(id, reason, priority) - Route to human
flag_for_legal(id, issue_type) - Legal team routing
draft_reply(context, tone, refs) - Generate reply
create_internal_ticket(title, body, assignee) - Create ticket
Database Schema
7 tables: contacts, threads, emails, actions,
knowledge_chunks, web_intelligence_cache, audit_log

See db/schema.sql for full schema.

Known Limitations
pgvector not available on PostgreSQL 18 Windows
→ Using Python cosine similarity (slower at scale)

Groq free tier 100k tokens/day
→ Rate limit hit during bulk seeding
→ Handled gracefully with fallback classification

Web scraper not implemented
→ /intelligence/reputation endpoint exists
→ Returns cached data if available
→ Would use httpx + BeautifulSoup in production

No WebSocket real-time updates
→ Frontend polls every 30 seconds
→ Sufficient for demo purposes

No Docker compose
→ Manual setup required
→ Would containerize in production