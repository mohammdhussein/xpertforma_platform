# XpertForma Platform

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Django-6.0-092E20?style=for-the-badge&logo=django&logoColor=white" alt="Django" />
  <img src="https://img.shields.io/badge/DRF-REST_API-red?style=for-the-badge" alt="Django REST Framework" />
  <img src="https://img.shields.io/badge/PostgreSQL-Database-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
</p>

**XpertForma Platform** is a Django REST API backend for a sports training management system.  
It is designed to help admins, coaches, and players manage training plans, sessions, player progress, and AI-assisted training suggestions.

---

## Table of Contents

- [Overview](#overview)
- [Main Features](#main-features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [AI Assistant](#ai-assistant)
- [API Documentation](#api-documentation)
- [Running Tests](#running-tests)
- [Database Sync Tool](#database-sync-tool)
- [Security Notes](#security-notes)
- [Git Workflow](#git-workflow)
- [Roadmap](#roadmap)

---

## Overview

XpertForma is a backend platform focused on sports training management. The system supports multiple user roles and provides APIs for authentication, coach/player management, training plans, sessions, progress tracking, and AI-assisted coaching workflows.

The project is built with a backend-first mindset and focuses on:

- Clean API structure
- Role-based access control
- Secure authentication
- Scalable Django app organization
- Practical admin and coach workflows
- AI assistant integration through a server-side API layer

---

## Main Features

### Authentication & Authorization

- JWT authentication using SimpleJWT
- Login/logout flow with refresh token invalidation
- Role-based access for Admin, Coach, and Player users
- Approved coach permission flow
- Password setup and invite-based player onboarding

### Admin Features

- Admin dashboard support
- Coach approval workflow
- Club and team management
- User and role management

### Coach Features

- Manage players
- Create and assign training plans
- Track player sessions
- View player progress and dashboard stats
- Generate AI-assisted training plan suggestions

### Player Features

- View assigned training plans
- Track training sessions
- Update session status
- View personal progress data

### AI Assistant

- Server-side Groq integration
- Permission-scoped backend context
- AI plan suggestions for coaches
- Structured plan options from 1 to 5 choices
- Server-side draft validation before confirmation
- Sanitized HTML response support for mobile display

---

## Tech Stack

| Category | Tools |
|---|---|
| Language | Python 3.12+ |
| Framework | Django 6.0 |
| API | Django REST Framework |
| Authentication | SimpleJWT |
| Database | PostgreSQL / SQLite for local development |
| Deployment Support | Gunicorn, WhiteNoise |
| API Docs | drf-spectacular |
| Environment Config | python-dotenv, dj-database-url |
| AI Integration | OpenAI-compatible Groq API |
| Validation / Sanitization | jsonschema, bleach |

---

## Project Structure

```text
accounts/              User, Coach, Player, Admin models and APIs
training/              Training plans, sessions, progress, and player workflows
organizations/         Clubs, teams, and organization-related models
website/               Server-rendered admin panel and public pages
xpertforma_platform/   Django settings, root URLs, WSGI/ASGI configuration
requirements.txt       Python dependencies
manage.py              Django command-line entry point
```

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/mohammdhussein/xpertforma_platform.git
cd xpertforma_platform
```

### 2. Create and activate a virtual environment

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create a `.env` file

Create a `.env` file in the project root and add your local configuration.

Minimal local example:

```env
SECRET_KEY=dev-secret-key
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
ALLOWED_HOSTS_EXTRA=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS_EXTRA=http://127.0.0.1:8000,http://localhost:8000
```

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. Run the development server

```bash
python manage.py runserver
```

The project will run locally at:

```text
http://127.0.0.1:8000/
```

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `SECRET_KEY` | Production | `dev-secret-key` only in debug | Django secret key |
| `DEBUG` | No | `False` | Enables debug mode |
| `DATABASE_URL` | No | `sqlite:///db.sqlite3` | Main database connection string |
| `LOCAL_DATABASE_URL` | No | `DATABASE_URL` | Local database alias used by sync commands |
| `RENDER_DATABASE_URL` | Sync only | Empty | Render database URL used by sync commands |
| `ALLOWED_HOSTS_EXTRA` | No | Empty | Comma-separated extra allowed hosts |
| `CSRF_TRUSTED_ORIGINS_EXTRA` | No | Empty | Comma-separated extra CSRF trusted origins |
| `EMAIL_HOST_USER` | Email features | Empty | SMTP username |
| `EMAIL_HOST_PASSWORD` | Email features | Empty | SMTP password |
| `PASSWORD_SETUP_DEEP_LINK_BASE` | No | Render URL | Base URL for player invite deep links |
| `AI_ASSISTANT_ENABLED` | No | `False` | Enables the AI assistant endpoint |
| `GROQ_API_KEY` | AI assistant | Empty | Server-side Groq API key |
| `GROQ_BASE_URL` | No | `https://api.groq.com/openai/v1` | Groq OpenAI-compatible API base URL |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Primary Groq chat model |
| `GROQ_FALLBACK_MODEL` | No | `openai/gpt-oss-20b` | Fallback Groq chat model |
| `AI_RESPONSE_TEMPERATURE` | No | `0.2` | AI generation temperature |
| `AI_RANDOM_SEED` | No | `7` | Seed used to reduce repeated-answer drift |
| `AI_MAX_CONTEXT_DAYS` | No | `14` | Default recent backend data window |
| `AI_CONVERSATION_CACHE_TTL_SECONDS` | No | `1800` | Server-side AI plan draft TTL |
| `AI_CHAT_HISTORY_MAX_PROMPT_MESSAGES` | No | `12` | Recent messages from the selected chat thread included as AI context |
| `AI_CHAT_HISTORY_MAX_PROMPT_CHARS` | No | `4000` | Max characters of recent chat history sent to Groq |

---

## AI Assistant

The mobile app communicates only with the Django backend. Django handles authentication, rejects unsupported client-supplied identity/context fields, prepares safe permission-scoped backend context, and calls Groq server-side only when language generation is needed.

### Local AI setup

Add these values to your local `.env` file:

```env
AI_ASSISTANT_ENABLED=True
GROQ_API_KEY=your_groq_api_key
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_FALLBACK_MODEL=openai/gpt-oss-20b
AI_RESPONSE_TEMPERATURE=0.2
AI_RANDOM_SEED=7
AI_MAX_CONTEXT_DAYS=14
AI_CONVERSATION_CACHE_TTL_SECONDS=1800
AI_CHAT_HISTORY_MAX_PROMPT_MESSAGES=12
AI_CHAT_HISTORY_MAX_PROMPT_CHARS=4000
```

### Chat example

The mobile app calls Django only. Django authenticates the user, rejects unsupported client-supplied identity/context
fields, routes safe backend-data questions to permission-scoped Django context, and answers clear factual questions
directly when possible. Questions that need language generation call Groq server-side. Coach plan requests resolve
player names from the signed-in coach's roster, ask Groq for 1 to 5 structured JSON plan options, validate and repair
the JSON when needed, store a server-side draft, render sanitized HTML, and return native app actions for confirmation.
Successful chat responses are also saved into ChatGPT-style chat threads. If the mobile app omits `chat_id`,
Django creates a new thread and returns its generated title. To continue a thread, the mobile app can either send
`chat_id` to `/api/ai/chat/` or post directly to `/api/ai/chats/<chat_uuid>/`. Django validates ownership, appends
the new messages, and includes recent messages from that thread as assistant context. Chat history list previews show
the latest user question.

Manual test after logging in and sending the JWT access token:

```http
POST http://127.0.0.1:8000/api/ai/chat/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "message": "What is my latest session?",
  "response_format": "html"
}
```

### Chat history examples

Continue an existing AI chat thread by sending the returned `chat_id`:

```http
POST http://127.0.0.1:8000/api/ai/chat/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "message": "What about tomorrow?",
  "response_format": "html",
  "chat_id": "<chat_uuid>"
}
```

Or continue directly inside one chat thread:

```http
POST http://127.0.0.1:8000/api/ai/chats/<chat_uuid>/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "message": "What about tomorrow?",
  "response_format": "html"
}
```

Load ChatGPT-style chat history:

```http
GET http://127.0.0.1:8000/api/ai/chats/?limit=20
Authorization: Bearer <access_token>
```

Load messages for one saved chat:

```http
GET http://127.0.0.1:8000/api/ai/chats/<chat_uuid>/?limit=50
Authorization: Bearer <access_token>
```

### Player weekly count example

```http
POST http://127.0.0.1:8000/api/ai/chat/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "message": "How many sessions did I complete this week?",
  "response_format": "html"
}
```

### Coach plan suggestion example

```http
POST http://127.0.0.1:8000/api/ai/chat/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "message": "Suggest 2 training plans for Ahmad Saleh",
  "response_format": "html"
}
```

### Plan confirmation example

```http
POST http://127.0.0.1:8000/api/ai/actions/confirm/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "action_type": "select_plan_option",
  "draft_id": "<draft_uuid>",
  "option_id": "option_1"
}
```

Plan requests can ask for 1 to 5 options. If no count is included, Django defaults to 3 options. The HTML response is for display only; the mobile app should render native buttons from the `actions` array.

---

## API Documentation

After running the local server, visit:

```text
http://127.0.0.1:8000/api-reference/
```

This page provides the interactive API documentation generated for the backend endpoints.

---

## Running Tests

Run the full test suite:

```bash
python manage.py test
```

Run Django system checks:

```bash
python manage.py check
```

Example targeted AI assistant test command:

```bash
python manage.py test ai_assistant.tests.test_coach_ai_assistant --keepdb
```

---

## Database Sync Tool

The project includes a database sync command for comparing and copying additions/edits between local and Render databases.

Preview both database counts without changing data:

```bash
python manage.py admin_database_sync
```

Apply additions and edits both ways:

```bash
python manage.py admin_database_sync --apply
```

Conflict handling:

```bash
python manage.py admin_database_sync --apply --conflict-winner local
```

Notes:

- The sync command does not delete records from either database.
- If the same primary key was edited in both places, Render wins by default.
- JSON backups are written to `local_db_backups/` before changes are applied.

---

## Security Notes

- Keep `.env` files private and never commit real secrets.
- Use a strong `SECRET_KEY` in production.
- Keep `DEBUG=False` in production.
- Store API keys such as `GROQ_API_KEY` only on the server.
- Do not send AI provider keys to mobile or frontend clients.
- Rotate any key immediately if it was ever exposed publicly.

Recommended `.gitignore` entries:

```gitignore
.env
*.sqlite3
db.sqlite3
__pycache__/
*.pyc
local_db_backups/
media/
staticfiles/
venv/
.venv/
```

---

## Git Workflow

This project follows a feature-branch workflow:

```text
feature/short-feature-name
fix/short-bug-description
docs/readme-update
refactor/module-name
```

Recommended commit style:

```text
feat(auth): add JWT login endpoint
fix(training): correct session status calculation
docs(readme): improve setup instructions
refactor(accounts): split coach approval service
test(ai): add assistant permission tests
```

---

## Roadmap

- Add GitHub Actions CI for tests
- Add `.env.example` for easier setup
- Add API screenshots or Swagger screenshots to README
- Add deployment link when the production API is ready
- Add more endpoint examples for auth, coach, player, and training modules
- Improve test coverage for core workflows

---

## Author

**Mohammd Hussein**  
Junior Backend Developer | Computer Science Student

- GitHub: [mohammdhussein](https://github.com/mohammdhussein)
- LinkedIn: [Mohammd Hussein](https://www.linkedin.com/in/mohammd-hussein-39b951172)
