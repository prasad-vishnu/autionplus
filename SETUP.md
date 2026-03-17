# Auction+ — Setup & Installation Guide

> **Stack:** FastAPI (backend) · Flask (frontend) · DuckDB (database) · Argon2 (password hashing) · JWT (sessions)

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Project Structure](#2-project-structure)
3. [Backend Setup (FastAPI)](#3-backend-setup-fastapi)
4. [Frontend Setup (Flask)](#4-frontend-setup-flask)
5. [Running the Application](#5-running-the-application)
6. [Default Credentials](#6-default-credentials)
7. [Environment Variables Reference](#7-environment-variables-reference)
8. [Security Notes](#8-security-notes)

---

## 1. Prerequisites

### Required Software

| Tool | Minimum Version | Download |
|------|----------------|----------|
| Python | 3.11 | https://www.python.org/downloads/ |
| pip | Ships with Python 3.11+ | — |

### Verify Your Installation

Open a terminal and run:

```bash
python --version
# Python 3.11.x or higher

pip --version
# pip 23.x or higher
```

> **Windows note:** If `python` is not recognised, try `python3` or ensure Python is added to your `PATH` during installation (tick the checkbox on the installer).

---

## 2. Project Structure

```
Auction+/
├── backend/                    # FastAPI application
│   ├── __init__.py
│   ├── main.py                 # App entry point
│   ├── database.py             # DuckDB connection & schema init
│   ├── auth.py                 # Argon2 hashing + JWT utilities
│   ├── models.py               # Pydantic request/response models
│   ├── dependencies.py         # FastAPI dependency injection (auth guards)
│   ├── routes/
│   │   ├── auth_routes.py      # /api/auth/*
│   │   ├── settings_routes.py  # /api/settings  (admin only)
│   │   └── dashboard_routes.py # /api/dashboard/*
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/                   # Flask application
│   ├── app.py                  # Flask routes & session management
│   ├── templates/
│   │   ├── base.html           # Shared layout + topbar
│   │   ├── login.html
│   │   ├── signup.html
│   │   ├── signup_disabled.html
│   │   ├── dashboard.html
│   │   ├── settings.html       # Admin only
│   │   ├── 403.html
│   │   └── 404.html
│   ├── static/
│   │   ├── css/style.css       # Light-blue theme
│   │   └── js/main.js
│   ├── requirements.txt
│   └── .env.example
│
├── data/                       # Auto-created — holds the DuckDB file
├── docs/
│   └── reference/              # UI reference images
├── start_backend.bat           # Windows one-click launcher (backend)
├── start_frontend.bat          # Windows one-click launcher (frontend)
└── SETUP.md                    # This file
```

---

## 3. Backend Setup (FastAPI)

### 3-a. Create a virtual environment

Open a terminal at the repository root (`Auction+/`) and run:

```bash
# Create the virtual environment inside the backend folder
python -m venv backend/venv
```

### 3-b. Activate the virtual environment

**Windows (Command Prompt / PowerShell):**

```bat
backend\venv\Scripts\activate
```

**macOS / Linux:**

```bash
source backend/venv/bin/activate
```

Your prompt should now show `(venv)` to confirm activation.

### 3-c. Install backend dependencies

```bash
pip install -r backend/requirements.txt
```

Key packages installed:

| Package | Purpose |
|---------|---------|
| `fastapi` | REST API framework |
| `uvicorn[standard]` | ASGI server for FastAPI |
| `duckdb` | Embedded analytical database |
| `argon2-cffi` | Argon2id password hashing (OWASP recommended) |
| `python-jose[cryptography]` | JWT creation and validation |
| `pydantic[email]` | Request/response validation |
| `python-multipart` | Form data parsing |
| `python-dotenv` | `.env` file loading |

### 3-d. Configure environment variables

```bash
# Copy the example file and edit it
copy backend\.env.example backend\.env
```

Open `backend/.env` in a text editor and set a strong secret key:

```env
SECRET_KEY=replace_this_with_a_long_random_string
ACCESS_TOKEN_EXPIRE_MINUTES=60
DB_PATH=data/auctionplus.duckdb
```

Generate a secure `SECRET_KEY` with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## 4. Frontend Setup (Flask)

### 4-a. Create a virtual environment

```bash
python -m venv frontend/venv
```

### 4-b. Activate the virtual environment

**Windows:**

```bat
frontend\venv\Scripts\activate
```

**macOS / Linux:**

```bash
source frontend/venv/bin/activate
```

### 4-c. Install frontend dependencies

```bash
pip install -r frontend/requirements.txt
```

| Package | Purpose |
|---------|---------|
| `flask` | Web framework / templating |
| `requests` | HTTP client to call the FastAPI backend |
| `python-dotenv` | `.env` file loading |

### 4-d. Configure environment variables

```bash
copy frontend\.env.example frontend\.env
```

Edit `frontend/.env`:

```env
FLASK_SECRET_KEY=replace_this_with_a_different_long_random_string
API_BASE_URL=http://127.0.0.1:8000
```

---

## 5. Running the Application

The backend and frontend run as **two separate processes**. You need two terminal windows open simultaneously.

### Terminal 1 — Start the Backend

```bash
# From the repository root
backend\venv\Scripts\activate          # Windows
# source backend/venv/bin/activate     # macOS/Linux

uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Expected output:

```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

> The `--reload` flag restarts the server automatically when you edit source files. Remove it in production.

**Or use the provided batch file (Windows only):**

```bat
start_backend.bat
```

---

### Terminal 2 — Start the Frontend

```bash
# From the repository root
frontend\venv\Scripts\activate         # Windows
# source frontend/venv/bin/activate    # macOS/Linux

flask --app frontend.app run --host 127.0.0.1 --port 5000
```

Expected output:

```
 * Running on http://127.0.0.1:5000
 * Debug mode: off
```

**Or use the provided batch file (Windows only):**

```bat
start_frontend.bat
```

---

### Access the Application

| URL | Description |
|-----|-------------|
| http://127.0.0.1:5000 | Flask frontend (start here) |
| http://127.0.0.1:8000/docs | FastAPI interactive API docs (Swagger UI) |
| http://127.0.0.1:8000/redoc | FastAPI ReDoc API reference |

---

## 6. Default Credentials

On first startup, `database.py` automatically creates the database schema and seeds one default admin account:

| Field | Value |
|-------|-------|
| Email | `admin@auctionplus.com` |
| Password | `Admin@1234` |
| Role | `admin` |

> **Change this password immediately after first login** by deleting the seeded row and creating a new admin account, or by adding a password-change endpoint.

---

## 7. Environment Variables Reference

### Backend (`backend/.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | *(required)* | Signs JWT tokens. Use a 32-byte+ random hex string. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | How long a login token stays valid. |
| `DB_PATH` | `data/auctionplus.duckdb` | File path for the DuckDB database. |

### Frontend (`frontend/.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_SECRET_KEY` | *(required)* | Signs Flask session cookies. Must differ from `SECRET_KEY`. |
| `API_BASE_URL` | `http://127.0.0.1:8000` | Base URL of the FastAPI backend. |

---

## 8. Security Notes

- **Argon2id** (time_cost=3, memory=64 MiB) is used for all passwords — significantly stronger than bcrypt or MD5.
- **JWT tokens** are stored in the Flask server-side session, not in `localStorage`, to prevent XSS theft.
- **All DuckDB queries use parameterised statements** (`?` placeholders) — no string interpolation in SQL.
- **RBAC** is enforced on both the FastAPI route level (`require_admin` dependency) and the Flask view level (`@admin_required` decorator).
- **allow_signup flag** is checked on every request to `/signup` — toggling it in Settings takes effect immediately with no restart required.
- **CORS** is restricted to `http://localhost:5000` and `http://127.0.0.1:5000`. Widen this only if deploying behind a reverse proxy.
- Never commit `.env` files to version control. Both are listed in `.gitignore` (add one if missing).
