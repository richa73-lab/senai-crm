import json
import httpx
import time

with open("data/email-data-advanced.json", "r") as f:
    emails = json.load(f)

for email in emails:
    try:
        response = httpx.post("http://localhost:8000/api/ingest", json=email, timeout=30)
        if response.status_code == 200:
            print(f"{email['message_id']} → {response.json().get('status')}")
        else:
            print(f"{email['message_id']} → ERROR {response.status_code}: {response.text[:100]}")
    except Exception as e:
        print(f"{email['message_id']} → FAILED: {str(e)[:100]}")
    time.sleep(0.5)

print("Done seeding all emails")