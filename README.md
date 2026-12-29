# DocuSense AI — Python Flask Workspace

A multi-theme Flask document workspace with **no API key required**, **RS256 JWK/JWT authentication**, **10 analysis modes**, PDF/DOCX/TXT/MD/CSV extraction + paste text, instant keyword stats, document comparison, opt-in saved history, and multi-format export.

## 1. Requirements
- Python 3.10+
- **No OpenAI API key is required** — the built-in local engine (`local_analyzer.py`) runs all 10 modes offline.
- *(Optional)* An OpenAI API key in `.env` if you want LLM-powered outputs (and live neural translation).

## 2. Install
Windows PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 3. Configure environment (optional)
Create a `.env` file to set a strong `FLASK_SECRET_KEY` (and optionally `OPENAI_API_KEY` / `OPENAI_MODEL`).
If `JWK_PRIVATE_KEY_PEM` is not set, `jwk_auth.py` automatically generates and caches a local RSA-2048 key in `jwk_private.pem` (git-ignored).

## 4. Run
```powershell
.\.venv\Scripts\python.exe app.py
```
Open `http://127.0.0.1:5000`.

## Key Features
- **No-API-Key Local Engine (`local_analyzer.py`)**: Term-frequency sentence ranking, extractive Q&A, action/date extraction, plain-English rewriting, study notes + fill-in-the-blank quiz, email drafts, slide outlines, and `difflib` two-document comparison.
- **Automatic Fallback**: In `Auto` mode, uses OpenAI when `OPENAI_API_KEY` is configured and working, otherwise seamlessly uses the local engine.
- **4 Switchable Themes**: Indigo (default), Midnight Dark, Ocean Teal, and Sage Classic.
- **Opt-In History & Multi-Export**: Raw uploaded files are never stored on disk; results are saved to SQLite only when checked. Export as `.txt`, `.md`, or Print/PDF.

## JWK / JWT Authentication Endpoints
- `GET /.well-known/jwks.json` — Public RFC 7517 JWK Set (`kty: RSA`, `alg: RS256`, `use: sig`, `kid`, `n`, `e`). Never exposes private key fields.
- `POST /api/auth/token` — Submit JSON or form `username` + `password` to receive a signed RS256 `Bearer` JWT (`access_token`, `expires_in`, `kid`).
- `GET /api/auth/me` — Verify the caller via either session cookie or `Authorization: Bearer <token>`.
- All `/api/*` endpoints (`/api/inspect`, `/api/analyze`, `/api/history`) accept both Flask session cookies and `Bearer` JWT tokens.

## Important
This is a local development starter. Before public deployment, use HTTPS, a strong `FLASK_SECRET_KEY`, `COOKIE_SECURE=true`, CSRF protection, rate limiting, and a production WSGI server (e.g., Gunicorn/Waitress).
