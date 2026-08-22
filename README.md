# ChatFlow AI - Full-Stack Chatbot

A beginner-friendly full-stack chatbot that follows this workflow:

```text
Browser UI -> Flask REST API -> Firestore context -> Gemini -> Browser UI
```

## Project files

```text
app.py                    Flask backend and REST API
templates/index.html      Frontend HTML
static/style.css          Frontend styling
static/app.js             Frontend JavaScript
data/knowledge_base.json  Local context fallback
scripts/seed_firestore.py Uploads local context to Firestore
```

## Run on Windows

1. Open this folder in VS Code.
2. Open **Terminal -> New Terminal**.
3. Make sure `app.py` and `requirements.txt` are listed:

```powershell
dir
```

4. Create and activate the Python environment:

```powershell
python -m venv venv
venv\Scripts\activate
```

5. Install packages:

```powershell
pip install -r requirements.txt
```

6. Copy `.env.example` and rename the copy to `.env`.
7. Add your Gemini key to `.env`:

```text
GEMINI_API_KEY=your_real_gemini_api_key
```

8. Start the app:

```powershell
python app.py
```

9. Open this in Chrome or Edge:

```text
http://127.0.0.1:5000
```

Keep the terminal running while using the chatbot.

## Firestore (optional for your first run)

The chatbot works first with `data/knowledge_base.json`. To use Firestore:

1. Create a Firebase project and enable Firestore Database.
2. Save the service-account JSON file in this folder as `serviceAccountKey.json`.
3. Put these values in `.env`:

```text
FIREBASE_SERVICE_ACCOUNT=serviceAccountKey.json
FIREBASE_PROJECT_ID=your-firebase-project-id
```

4. Upload the sample records:

```powershell
python scripts/seed_firestore.py
```

## Security

Never upload `.env`, the Gemini API key, or `serviceAccountKey.json` to GitHub.
