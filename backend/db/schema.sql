CREATE TABLE contacts (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    company VARCHAR(255),
    status VARCHAR(50) DEFAULT 'Active',
    account_value NUMERIC(10,2) DEFAULT 0,
    churn_risk_score NUMERIC(3,2) DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    last_contact_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE threads (
    id SERIAL PRIMARY KEY,
    thread_id VARCHAR(255) UNIQUE NOT NULL,
    subject VARCHAR(500),
    sender_email VARCHAR(255),
    first_seen_at TIMESTAMP DEFAULT NOW(),
    last_updated_at TIMESTAMP DEFAULT NOW(),
    status VARCHAR(50) DEFAULT 'Open',
    assigned_to VARCHAR(255)
);

CREATE TABLE emails (
    id SERIAL PRIMARY KEY,
    thread_id INTEGER REFERENCES threads(id),
    message_id VARCHAR(255) UNIQUE NOT NULL,
    sender VARCHAR(255),
    subject VARCHAR(500),
    body TEXT,
    timestamp TIMESTAMP,
    sentiment_score NUMERIC(3,2),
    category VARCHAR(100),
    urgency VARCHAR(50),
    requires_human BOOLEAN DEFAULT FALSE,
    confidence NUMERIC(3,2),
    raw_entities JSONB,
    status VARCHAR(50) DEFAULT 'Received'
);

CREATE TABLE actions (
    id SERIAL PRIMARY KEY,
    email_id INTEGER REFERENCES emails(id),
    agent_reasoning_log JSONB,
    action_type VARCHAR(100),
    proposed_content TEXT,
    is_approved BOOLEAN DEFAULT FALSE,
    approved_by VARCHAR(255),
    executed_at TIMESTAMP
);

CREATE TABLE knowledge_chunks (
    id SERIAL PRIMARY KEY,
    source_doc VARCHAR(255),
    chunk_text TEXT,
    embedding TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE web_intelligence_cache (
    id SERIAL PRIMARY KEY,
    source_url VARCHAR(500),
    target_entity VARCHAR(255),
    scraped_data JSONB,
    scraped_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP
);

CREATE TABLE audit_log (
    id SERIAL PRIMARY KEY,
    entity_type VARCHAR(100),
    entity_id INTEGER,
    action VARCHAR(255),
    performed_by VARCHAR(255),
    timestamp TIMESTAMP DEFAULT NOW(),
    diff JSONB
);

CREATE INDEX idx_emails_thread ON emails(thread_id);
CREATE INDEX idx_emails_sender ON emails(sender);
CREATE INDEX idx_emails_timestamp ON emails(timestamp);
CREATE INDEX idx_threads_sender ON threads(sender_email);
CREATE INDEX idx_contacts_email ON contacts(email);