"""
Settings routes — admin only.
Toggle the allow_signup flag stored in the settings table.
"""
import base64
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from backend.auth import hash_password
from backend.database import get_connection
from backend.dependencies import require_admin
from backend.models import (
    SettingsOut,
    SettingsUpdate,
    MessageResponse,
    UserOut,
    AdminUserCreate,
    AdminUserUpdate,
)

router = APIRouter(prefix="/api/settings", tags=["settings"])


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


def _decode_photo_base64(photo_base64: str | None) -> bytes | None:
    if not photo_base64:
        return None
    try:
        return base64.b64decode(photo_base64, validate=True)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid profile photo upload.",
        ) from exc


@router.get("", response_model=SettingsOut)
def get_settings(admin: dict = Depends(require_admin)):
    con = get_connection()
    try:
        row = con.execute("SELECT allow_signup FROM settings WHERE id = ?", [1]).fetchone()
    finally:
        con.close()

    if not row:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Settings row missing")
    return SettingsOut(allow_signup=bool(row[0]))


@router.put("", response_model=MessageResponse)
def update_settings(body: SettingsUpdate, admin: dict = Depends(require_admin)):
    admin_id = int(admin["sub"])
    now = datetime.now(timezone.utc)

    con = get_connection()
    try:
        con.execute(
            """
            UPDATE settings
               SET allow_signup = ?,
                   updated_at   = ?,
                   updated_by   = ?
             WHERE id = ?
            """,
            [body.allow_signup, now, admin_id, 1],
        )
        con.commit()
    finally:
        con.close()

    state = "enabled" if body.allow_signup else "disabled"
    return MessageResponse(message=f"Sign-up has been {state}.")


@router.get("/users", response_model=List[UserOut])
def list_users(admin: dict = Depends(require_admin)):
    con = get_connection()
    try:
        rows = con.execute(
            """
                        SELECT id, username, email, role, designation, phone_number, location, profile_photo_blob
              FROM users
             ORDER BY id ASC
            """
        ).fetchall()
    finally:
        con.close()

    return [
        UserOut(
            id=row[0],
            username=row[1],
            email=row[2],
            role=row[3],
            designation=row[4],
            phone_number=row[5],
            location=row[6],
            profile_photo=_blob_to_data_url(row[7]),
        )
        for row in rows
    ]


@router.post("/users", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def create_user(body: AdminUserCreate, admin: dict = Depends(require_admin)):
    profile_photo_blob = _decode_photo_base64(body.profile_photo_base64)

    con = get_connection()
    try:
        existing = con.execute("SELECT id FROM users WHERE email = ?", [body.email]).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        max_id = con.execute("SELECT COALESCE(MAX(id), 0) FROM users").fetchone()[0]
        new_id = max_id + 1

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
                hash_password(body.password),
                body.role,
                body.designation,
                body.phone_number,
                body.location,
                profile_photo_blob,
            ],
        )
        con.commit()
    finally:
        con.close()

    return MessageResponse(message="User created successfully.")


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int, admin: dict = Depends(require_admin)):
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


@router.put("/users/{user_id}", response_model=MessageResponse)
def update_user(user_id: int, body: AdminUserUpdate, admin: dict = Depends(require_admin)):
    con = get_connection()
    try:
        target = con.execute(
            "SELECT id, password_hash, profile_photo_blob FROM users WHERE id = ?",
            [user_id],
        ).fetchone()
        if not target:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        current_password_hash = target[1]
        profile_photo_blob = target[2]
        if body.profile_photo_base64 is not None:
            profile_photo_blob = _decode_photo_base64(body.profile_photo_base64)

        password_hash_to_store = current_password_hash
        if body.password is not None:
            password_hash_to_store = hash_password(body.password)

        existing = con.execute(
            "SELECT id FROM users WHERE email = ? AND id <> ?",
            [body.email, user_id],
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        con.execute(
            """
            UPDATE users
               SET username = ?,
                   email = ?,
                   password_hash = ?,
                   role = ?,
                   designation = ?,
                   phone_number = ?,
                   location = ?,
                 profile_photo_blob = ?
             WHERE id = ?
            """,
            [
                body.username,
                body.email,
                password_hash_to_store,
                body.role,
                body.designation,
                body.phone_number,
                body.location,
                profile_photo_blob,
                user_id,
            ],
        )
        con.commit()
    finally:
        con.close()

    return MessageResponse(message="User updated successfully.")
