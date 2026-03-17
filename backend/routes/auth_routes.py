"""
Auth routes: login, signup, current-user, and signup-status check.
All DuckDB interactions use parameterized queries.
"""
import base64
from fastapi import APIRouter, HTTPException, status, Depends

from backend.database import get_connection
from backend.auth import hash_password, verify_password, create_access_token
from backend.models import LoginRequest, SignupRequest, TokenResponse, UserOut, MessageResponse
from backend.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _guess_image_mime(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def _blob_to_data_url(blob: bytes | None) -> str | None:
    if not blob:
        return None
    b64 = base64.b64encode(blob).decode("ascii")
    return f"data:{_guess_image_mime(blob)};base64,{b64}"


def _signup_allowed(con) -> bool:
    """Check the allow_signup flag in settings (parameterized read)."""
    row = con.execute("SELECT allow_signup FROM settings WHERE id = ?", [1]).fetchone()
    return bool(row and row[0])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    con = get_connection()
    try:
        row = con.execute(
            "SELECT id, username, email, password_hash, role, profile_photo_blob FROM users WHERE email = ?",
            [body.email],
        ).fetchone()
    finally:
        con.close()

    if not row or not verify_password(body.password, row[3]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    token = create_access_token({"sub": str(row[0]), "role": row[4], "username": row[1]})
    return TokenResponse(access_token=token, role=row[4], username=row[1])


@router.post("/signup", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest):
    con = get_connection()
    try:
        if not _signup_allowed(con):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Sign-up option is currently disabled.",
            )

        # Check email uniqueness
        existing = con.execute(
            "SELECT id FROM users WHERE email = ?", [body.email]
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        # Determine next id
        max_id = con.execute("SELECT COALESCE(MAX(id), 0) FROM users").fetchone()[0]
        new_id = max_id + 1
        hashed = hash_password(body.password)

        con.execute(
            """
            INSERT INTO users (
                id, username, email, password_hash, role,
                designation, phone_number, location, profile_photo_blob
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                new_id,
                body.username,
                body.email,
                hashed,
                "engineer",
                body.designation,
                body.phone_number,
                body.location,
                None,
            ],
        )
        con.commit()
    finally:
        con.close()

    return MessageResponse(message="Account created successfully. Please log in.")


@router.get("/me", response_model=UserOut)
def current_user(payload: dict = Depends(get_current_user)):
    user_id = int(payload["sub"])
    con = get_connection()
    try:
        row = con.execute(
            """
                        SELECT id, username, email, role, designation, phone_number, location, profile_photo_blob
              FROM users
             WHERE id = ?
            """,
            [user_id],
        ).fetchone()
    finally:
        con.close()

    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserOut(
        id=row[0],
        username=row[1],
        email=row[2],
        role=row[3],
        designation=row[4],
        phone_number=row[5],
        location=row[6],
        profile_photo=_blob_to_data_url(row[7]),
    )


@router.get("/signup-status", response_model=dict)
def signup_status():
    """Public endpoint: lets the frontend know whether sign-up is open."""
    con = get_connection()
    try:
        allowed = _signup_allowed(con)
    finally:
        con.close()
    return {"allow_signup": allowed}
