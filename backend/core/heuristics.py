SPAM_KEYWORDS = [
    "boost your seo", "front page of google", "click here to claim",
    "limited offer", "make money fast", "inheritance", "processing fee",
    "bank account details", "nigerian prince", "wealth transfer",
    "collab opportunity", "pure win-win", "quick question for the right person"
]

SPAM_DOMAINS = [
    "marketing-guru.io", "wealth-transfer.com", "spammy-outreach.com",
    "coldoutreach.com", "anon-collective.net"
]

URGENCY_KEYWORDS = [
    "urgent", "p0", "legal", "cease and desist", "production down",
    "losing", "per minute", "immediately", "critical", "asap"
]

SECURITY_KEYWORDS = [
    "ransomware", "exfiltrated", "dark web", "btc", "bitcoin",
    "suspicious login", "unknown location", "data breach", "pay now",
    "we have your data"
]

INTERNAL_DOMAINS = ["internal.com", "mycompany.com"]

def run_heuristics(sender: str, subject: str, body: str) -> dict:
    text = f"{subject} {body}".lower()
    domain = sender.split("@")[-1].lower() if "@" in sender else ""

    result = {
        "is_spam": False,
        "is_internal": False,
        "is_security": False,
        "urgency": "Low",
        "priority_score": 0,
        "flag_reason": None
    }

    # internal check
    if domain in INTERNAL_DOMAINS:
        result["is_internal"] = True
        result["flag_reason"] = "Internal email"
        return result

    # spam check
    if domain in SPAM_DOMAINS or any(k in text for k in SPAM_KEYWORDS):
        result["is_spam"] = True
        result["flag_reason"] = "Spam detected"
        return result

    # security check
    if any(k in text for k in SECURITY_KEYWORDS):
        result["is_security"] = True
        result["urgency"] = "Critical"
        result["priority_score"] = 100
        result["flag_reason"] = "Security threat detected"
        return result

    # urgency check
    if any(k in text for k in URGENCY_KEYWORDS):
        result["urgency"] = "High"
        result["priority_score"] = 80

    return result