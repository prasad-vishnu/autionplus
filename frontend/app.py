"""
Flask frontend — renders server-side pages and proxies API calls to FastAPI.
Run with: python -m flask --app frontend.app run --port 5000
"""
import os
import base64
import requests
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
    abort,
)
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "CHANGE_ME_FLASK_SECRET_LONG_RANDOM_STRING")

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")


# ── Helpers ───────────────────────────────────────────────────────────────────

def api(method: str, path: str, **kwargs):
    """Make an authenticated request to the FastAPI backend."""
    headers = kwargs.pop("headers", {})
    token = session.get("token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"{API_BASE}{path}"
    resp = requests.request(method, url, headers=headers, timeout=10, **kwargs)
    return resp


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "token" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "token" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            abort(403)
        return f(*args, **kwargs)
    return decorated


def _signup_open() -> bool:
    """Check FastAPI's public endpoint to see if sign-up is enabled."""
    try:
        r = requests.get(f"{API_BASE}/api/auth/signup-status", timeout=5)
        return r.json().get("allow_signup", False)
    except Exception:
        return False


@app.context_processor
def inject_topbar_profile_photo():
    if "token" not in session:
        return {"topbar_profile_photo": None}
    try:
        me = api("GET", "/api/auth/me")
        if me.status_code == 200:
            return {"topbar_profile_photo": me.json().get("profile_photo")}
    except Exception:
        pass
    return {"topbar_profile_photo": None}


def _user_form_payload() -> dict:
    """Build create/update payload from admin user form."""
    photo = request.files.get("profile_photo")
    photo_base64 = None
    if photo and photo.filename:
        file_bytes = photo.read()
        if file_bytes:
            photo_base64 = base64.b64encode(file_bytes).decode("ascii")

    return {
        "username": request.form.get("username", "").strip(),
        "email": request.form.get("email", "").strip(),
        "password": request.form.get("password", ""),
        "role": request.form.get("role", "engineer").strip().lower(),
        "designation": request.form.get("designation", "").strip(),
        "phone_number": request.form.get("phone_number", "").strip() or None,
        "location": request.form.get("location", "").strip(),
        "profile_photo_base64": photo_base64,
    }


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "token" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "token" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        try:
            resp = requests.post(
                f"{API_BASE}/api/auth/login",
                json={"email": email, "password": password},
                timeout=10,
            )
        except requests.exceptions.ConnectionError:
            flash("Cannot connect to the backend service. Please try again.", "danger")
            return render_template("login.html")

        if resp.status_code == 200:
            data = resp.json()
            session["token"] = data["access_token"]
            session["role"] = data["role"]
            session["username"] = data["username"]
            return redirect(url_for("dashboard"))
        else:
            detail = resp.json().get("detail", "Invalid credentials.")
            flash(detail, "danger")

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "token" in session:
        return redirect(url_for("dashboard"))

    if not _signup_open():
        return render_template("signup_disabled.html")

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        designation = request.form.get("designation", "").strip()
        phone_number = request.form.get("phone_number", "").strip()
        location = request.form.get("location", "").strip()

        try:
            resp = requests.post(
                f"{API_BASE}/api/auth/signup",
                json={
                    "username": username,
                    "email": email,
                    "password": password,
                    "designation": designation or None,
                    "phone_number": phone_number or None,
                    "location": location or None,
                },
                timeout=10,
            )
        except requests.exceptions.ConnectionError:
            flash("Cannot connect to the backend service. Please try again.", "danger")
            return render_template("signup.html")

        if resp.status_code == 201:
            flash("Account created! Please log in.", "success")
            return redirect(url_for("login"))
        else:
            detail = resp.json().get("detail", "Registration failed.")
            flash(detail, "danger")

    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ── Application routes ────────────────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    try:
        resp = api("GET", "/api/dashboard/stats")
        stats = resp.json() if resp.status_code == 200 else {}
    except Exception:
        stats = {}
    return render_template("dashboard.html", stats=stats)


@app.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        allow = request.form.get("allow_signup") == "on"
        try:
            resp = api("PUT", "/api/settings", json={"allow_signup": allow})
            if resp.status_code == 200:
                flash(resp.json().get("message", "Settings updated."), "success")
            else:
                flash(resp.json().get("detail", "Update failed."), "danger")
        except Exception:
            flash("Failed to reach backend.", "danger")
        return redirect(url_for("settings"))

    # GET — load current settings
    try:
        resp = api("GET", "/api/settings")
        current = resp.json() if resp.status_code == 200 else {"allow_signup": False}
    except Exception:
        current = {"allow_signup": False}

    try:
        users_resp = api("GET", "/api/settings/users")
        users = users_resp.json() if users_resp.status_code == 200 else []
    except Exception:
        users = []

    return render_template("settings.html", settings=current, users=users)


@app.route("/settings/users/new", methods=["GET", "POST"])
@admin_required
def add_user():
    if request.method == "POST":
        payload = _user_form_payload()
        if payload["profile_photo_base64"] is None:
            payload.pop("profile_photo_base64")
        try:
            resp = api("POST", "/api/settings/users", json=payload)
            if resp.status_code == 201:
                flash(resp.json().get("message", "User created successfully."), "success")
                return redirect(url_for("settings"))
            flash(resp.json().get("detail", "Failed to create user."), "danger")
        except Exception:
            flash("Failed to reach backend.", "danger")
        # Keep create form blank when rendered again.
        return render_template("user_form.html", mode="create", user={})

    return render_template("user_form.html", mode="create", user={})


@app.route("/settings/users/<int:user_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_user(user_id: int):
    if request.method == "POST":
        payload = _user_form_payload()
        if not payload.get("password"):
            payload.pop("password", None)
        if payload["profile_photo_base64"] is None:
            payload.pop("profile_photo_base64")
        try:
            resp = api("PUT", f"/api/settings/users/{user_id}", json=payload)
            if resp.status_code == 200:
                flash(resp.json().get("message", "User updated successfully."), "success")
                return redirect(url_for("settings"))
            flash(resp.json().get("detail", "Failed to update user."), "danger")
        except Exception:
            flash("Failed to reach backend.", "danger")

        payload["id"] = user_id
        return render_template("user_form.html", mode="edit", user=payload)

    try:
        resp = api("GET", f"/api/settings/users/{user_id}")
        if resp.status_code == 200:
            return render_template("user_form.html", mode="edit", user=resp.json())
        flash(resp.json().get("detail", "User not found."), "danger")
    except Exception:
        flash("Failed to reach backend.", "danger")
    return redirect(url_for("settings"))


# ── Error handlers ────────────────────────────────────────────────────────────

@app.errorhandler(403)
def forbidden(e):
    return render_template("403.html"), 403


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)
