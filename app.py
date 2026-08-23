import os
import re
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from google import genai
from google.genai import types

try:
    import firebase_admin
    from firebase_admin import credentials, firestore
except ImportError:
    firebase_admin = None
    credentials = None
    firestore = None

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
FIREBASE_SERVICE_ACCOUNT = os.getenv("FIREBASE_SERVICE_ACCOUNT", "").strip()
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "").strip()
KNOWLEDGE_COLLECTION = os.getenv("KNOWLEDGE_COLLECTION", "knowledge_base")

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
db = None


def init_firestore():
    """Initialize Firestore when credentials are available."""
    global db

    if db is not None:
        return db

    if firebase_admin is None:
        return None

    try:
        if not firebase_admin._apps:
            if FIREBASE_SERVICE_ACCOUNT:
                service_path = Path(FIREBASE_SERVICE_ACCOUNT)
                if not service_path.is_absolute():
                    service_path = BASE_DIR / service_path
                cred = credentials.Certificate(str(service_path))
                firebase_admin.initialize_app(
                    cred,
                    {"projectId": FIREBASE_PROJECT_ID} if FIREBASE_PROJECT_ID else None,
                )
            else:
                # Uses Google Application Default Credentials.
                firebase_admin.initialize_app()

        db = firestore.client()
        return db
    except Exception as exc:
        print(f"[Firestore] Not available: {exc}")
        return None


def load_local_knowledge():
    """Fallback knowledge base for learning/testing if Firestore is not configured."""
    import json

    path = BASE_DIR / "data" / "knowledge_base.json"
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def get_relevant_context(query, limit=4):
    """
    Fetch knowledge records from Firestore and rank them with simple keyword
    matching. This is intentionally beginner-friendly and does not require
    a vector database.
    """
    records = []
    firestore_db = init_firestore()

    if firestore_db:
        try:
            docs = firestore_db.collection(KNOWLEDGE_COLLECTION).stream()
            for doc in docs:
                item = doc.to_dict() or {}
                item["_id"] = doc.id
                records.append(item)
        except Exception as exc:
            print(f"[Firestore] Read failed: {exc}")

    if not records:
        records = load_local_knowledge()

    query_words = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
    ranked = []

    for item in records:
        text = " ".join(
            str(item.get(key, ""))
            for key in ("title", "content", "keywords")
        ).lower()
        score = sum(1 for word in query_words if len(word) > 2 and word in text)
        ranked.append((score, item))

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    selected = [item for score, item in ranked[:limit] if score > 0]

    # If there is no keyword match, provide a small amount of general context.
    if not selected:
        selected = records[: min(limit, len(records))]

    return selected


def format_context(records):
    if not records:
        return "No knowledge-base records were found."

    parts = []
    for item in records:
        title = item.get("title", "Knowledge-base information")
        content = item.get("content", "")
        parts.append(f"Source topic: {title}\nInformation: {content}")
    return "\n\n".join(parts)


def build_prompt(user_message, history, context):
    system_instruction = """
You are a helpful general-purpose AI chatbot for an educational/demo project.

Rules:
1. Give clear, friendly, and concise answers.
2. Use the supplied knowledge-base context when it is relevant.
3. Do not invent facts, sources, private information, or capabilities.
4. If the knowledge-base context does not contain the answer, say so clearly
   and provide a helpful general response when possible.
5. Do not provide instructions that could cause harm, break the law, or expose
   private data. Offer a safe alternative instead.
6. Ask one short follow-up question if the user's request is unclear.
""".strip()

    history_text = ""
    for message in (history or [])[-8:]:
        role = "User" if message.get("role") == "user" else "Assistant"
        content = str(message.get("content", "")).strip()
        if content:
            history_text += f"{role}: {content}\n"

    return f"""
{system_instruction}

KNOWLEDGE-BASE CONTEXT:
{context}

RECENT CONVERSATION:
{history_text or "No previous conversation."}

CURRENT USER MESSAGE:
{user_message}

Write the best safe response to the current user message.
""".strip()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "gemini_configured": bool(GEMINI_API_KEY),
        "firestore_configured": bool(init_firestore()),
        "model": GEMINI_MODEL,
    })


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    user_message = str(data.get("message", "")).strip()
    history = data.get("history", [])

    if not user_message:
        return jsonify({"error": "Please enter a message."}), 400

    if len(user_message) > 4000:
        return jsonify({"error": "Message is too long. Please keep it under 4000 characters."}), 400

    if gemini_client is None:
        return jsonify({
            "error": "Gemini is not configured. Add GEMINI_API_KEY to the .env file."
        }), 500

    try:
        context_records = get_relevant_context(user_message)
        context = format_context(context_records)
        prompt = build_prompt(user_message, history, context)

        response = gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=700,
            ),
        )

        answer = (response.text or "").strip()
        if not answer:
            answer = "I could not generate a response. Please try again."

        return jsonify({
            "answer": answer,
            "context_topics": [
                item.get("title", "Knowledge-base information")
                for item in context_records
            ],
        })

    except Exception as exc:
        print(f"[Gemini] Request failed: {exc}")
        return jsonify({
            "error": "The chatbot could not process your request right now. "
                     "Please check your API configuration and try again."
        }), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    app.run(host="127.0.0.1", port=port, debug=debug)
