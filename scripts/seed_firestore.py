"""
Upload the sample chatbot knowledge base into Firestore.

Before running:
1. Create a Firebase project.
2. Enable Firestore Database.
3. Put your service-account JSON file in the project root.
4. Set FIREBASE_SERVICE_ACCOUNT in .env.
5. Run: python scripts/seed_firestore.py
"""

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, firestore

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

service_account = os.getenv("FIREBASE_SERVICE_ACCOUNT", "serviceAccountKey.json")
service_path = Path(service_account)
if not service_path.is_absolute():
    service_path = ROOT / service_path

collection_name = os.getenv("KNOWLEDGE_COLLECTION", "knowledge_base")

if not service_path.exists():
    print(f"Service account file not found: {service_path}")
    sys.exit(1)

if not firebase_admin._apps:
    firebase_admin.initialize_app(credentials.Certificate(str(service_path)))

db = firestore.client()

with open(ROOT / "data" / "knowledge_base.json", "r", encoding="utf-8") as f:
    records = json.load(f)

for index, record in enumerate(records, start=1):
    doc_id = f"health_topic_{index}"
    db.collection(collection_name).document(doc_id).set(record)
    print(f"Uploaded: {doc_id} - {record['title']}")

print("Firestore knowledge base setup complete.")
