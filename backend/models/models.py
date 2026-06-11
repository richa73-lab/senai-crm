from sqlalchemy import Column, Integer, String, Text, Boolean, Numeric, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class Contact(Base):
    __tablename__ = "contacts"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(255))
    company = Column(String(255))
    status = Column(String(50), default="Active")
    account_value = Column(Numeric(10, 2), default=0)
    churn_risk_score = Column(Numeric(3, 2), default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_contact_at = Column(DateTime, default=datetime.utcnow)

class Thread(Base):
    __tablename__ = "threads"
    id = Column(Integer, primary_key=True)
    thread_id = Column(String(255), unique=True, nullable=False)
    subject = Column(String(500))
    sender_email = Column(String(255))
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_updated_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default="Open")
    assigned_to = Column(String(255))

class Email(Base):
    __tablename__ = "emails"
    id = Column(Integer, primary_key=True)
    thread_id = Column(Integer, ForeignKey("threads.id"))
    message_id = Column(String(255), unique=True, nullable=False)
    sender = Column(String(255))
    subject = Column(String(500))
    body = Column(Text)
    timestamp = Column(DateTime)
    sentiment_score = Column(Numeric(3, 2))
    category = Column(String(100))
    urgency = Column(String(50))
    requires_human = Column(Boolean, default=False)
    confidence = Column(Numeric(3, 2))
    raw_entities = Column(JSONB)
    status = Column(String(50), default="Received")

class Action(Base):
    __tablename__ = "actions"
    id = Column(Integer, primary_key=True)
    email_id = Column(Integer, ForeignKey("emails.id"))
    agent_reasoning_log = Column(JSONB)
    action_type = Column(String(100))
    proposed_content = Column(Text)
    is_approved = Column(Boolean, default=False)
    approved_by = Column(String(255))
    executed_at = Column(DateTime)

class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"
    id = Column(Integer, primary_key=True)
    source_doc = Column(String(255))
    chunk_text = Column(Text)
    embedding = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class WebIntelligenceCache(Base):
    __tablename__ = "web_intelligence_cache"
    id = Column(Integer, primary_key=True)
    source_url = Column(String(500))
    target_entity = Column(String(255))
    scraped_data = Column(JSONB)
    scraped_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)

class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    entity_type = Column(String(100))
    entity_id = Column(Integer)
    action = Column(String(255))
    performed_by = Column(String(255))
    timestamp = Column(DateTime, default=datetime.utcnow)
    diff = Column(JSONB)