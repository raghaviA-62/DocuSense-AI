# DocuSense AI

**A cost-conscious document workspace built with Python and Flask.** Upload a document, choose an analysis mode, and turn lengthy content into useful summaries, answers, notes, and comparisons — with a built-in local analysis engine that works without an external API key.

## Highlights

- **10 document analysis modes:** Executive Summary, Document Q&A, Key Takeaways, Action Items, Study Notes, Plain English, Email Summary, Slide Outline, Translate Summary, and Compare 2 Docs.
- **Local-first processing:** the built-in analyzer supports core workflows without requiring a paid LLM API.
- **Optional AI enhancement:** configure an OpenAI API key to enable LLM-powered outputs; Auto mode can fall back to local analysis when the API is unavailable.
- **Multiple document formats:** PDF, DOCX, TXT, Markdown, and CSV, plus pasted text.
- **Document comparison:** identify shared content, additions, removals, and notable differences between two documents.
- **Authentication:** Flask session authentication and RS256 JWT access tokens, with a public JWK endpoint.
- **User-controlled history:** save analysis results only when the history option is selected.
- **Export options:** export results as TXT or Markdown, or use browser print/PDF.
- **Four interface themes:** Indigo, Midnight Dark, Ocean Teal, and Sage Classic.

## Tech Stack

- Python 3.10+
- Flask
- HTML, CSS, JavaScript
- SQLite
- OpenAI Python SDK (optional)
- PyJWT and cryptography (RS256/JWK authentication)
- pypdf and python-docx (document extraction)

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/raghaviA-62/DocuSense-AI.git
cd DocuSense-AI
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables (optional)

The local analysis engine does not require an API key. To use optional OpenAI-powered analysis, create a local `.env` file in the project directory and configure:

```env
FLASK_SECRET_KEY=replace-with-a-long-random-secret
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini
FLASK_DEBUG=false
COOKIE_SECURE=false
```

Use a unique, strong `FLASK_SECRET_KEY`. Keep your real `.env` file private; it is excluded by `.gitignore`. Set `COOKIE_SECURE=true` when serving the application over HTTPS.

### 5. Start the application

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

## Project Structure

```text
DocuSense-AI/
├── app.py                 # Flask application and API routes
├── jwk_auth.py            # JWK/JWT authentication helpers
├── local_analyzer.py      # Offline/local document analysis engine
├── requirements.txt       # Python dependencies
├── templates/
│   ├── landing.html       # Landing page
│   ├── auth.html          # Authentication interface
│   └── index.html         # Document workspace
└── static/
    ├── style.css          # Application styles and themes
    └── theme.js           # Theme behavior
```

## Authentication API

- `GET /.well-known/jwks.json` — returns the public JWK Set.
- `POST /api/auth/token` — issues an RS256 bearer access token.
- `GET /api/auth/me` — returns the authenticated user's profile.
- Protected `/api/*` endpoints accept the Flask session or a bearer JWT.

## Security Notes

This project is intended as a local development starter. Before deploying it publicly:

- Run behind HTTPS and enable secure cookies.
- Set a strong, unique Flask secret key.
- Keep private keys, API keys, local databases, and uploaded documents out of Git.
- Add CSRF protection and rate limiting where appropriate.
- Use a production WSGI server rather than Flask's development server.
- Review authentication, session, and data-retention behavior for your deployment requirements.

## Author

**Raghavikasini A**  
[GitHub: @raghaviA-62](https://github.com/raghaviA-62)

---

*DocuSense AI — understand documents, not just read them.*
