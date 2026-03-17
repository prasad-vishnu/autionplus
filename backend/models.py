"""
Pydantic request / response models for the FastAPI layer.
"""
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator


# ── Auth ──────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str        # str, not EmailStr — strict validation blocks non-standard TLDs at login
    password: str


class SignupRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    designation: Optional[str] = None
    phone_number: Optional[str] = None
    location: Optional[str] = None

    @field_validator("username")
    @classmethod
    def username_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Username must not be blank")
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        return v

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    @field_validator("designation", "phone_number", "location")
    @classmethod
    def optional_fields_trimmed(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        trimmed = v.strip()
        return trimmed or None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str
    designation: Optional[str] = None
    phone_number: Optional[str] = None
    location: Optional[str] = None
    profile_photo: Optional[str] = None

    @property
    def full_name(self) -> str:
        return self.username


# ── Settings ──────────────────────────────────────────────────────────────────

class SettingsOut(BaseModel):
    allow_signup: bool


class SettingsUpdate(BaseModel):
    allow_signup: bool


class AdminUserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str
    designation: str
    phone_number: Optional[str] = None
    location: str
    profile_photo_base64: Optional[str] = None

    @field_validator("username", "designation", "location")
    @classmethod
    def required_text_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Field must not be blank")
        return v

    @field_validator("password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    @field_validator("role")
    @classmethod
    def role_allowed(cls, v: str) -> str:
        role = v.strip().lower()
        if role not in {"admin", "engineer"}:
            raise ValueError("Role must be either admin or engineer")
        return role

    @field_validator("phone_number")
    @classmethod
    def normalize_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        trimmed = v.strip()
        return trimmed or None

    @field_validator("profile_photo_base64")
    @classmethod
    def normalize_photo_base64(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        trimmed = v.strip()
        return trimmed or None


class AdminUserUpdate(AdminUserCreate):
    password: Optional[str] = None

    @field_validator("password")
    @classmethod
    def optional_password_strength(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        trimmed = v.strip()
        if not trimmed:
            return None
        if len(trimmed) < 8:
            raise ValueError("Password must be at least 8 characters")
        return trimmed


# ── Generic ───────────────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str
