import hashlib
import hmac
import json
import logging
import secrets
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt
import psycopg
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.rows import dict_row

from backend.config import (
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
    USERS_STORE_PATH,
    get_formatted_database_url,
)

logger = logging.getLogger("Travel_Agent.auth")

_bearer_scheme = HTTPBearer(auto_error=False)
_store_lock = threading.Lock()
_pg_initialized = False
_use_postgres = False


def _hash_password(password: str) -> str:
    """Hash a plaintext password using scrypt with a 16-byte random salt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password in constant time against stored scrypt hash."""
    try:
        algo, salt_hex, digest_hex = stored_hash.split("$", 2)
        if algo != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        computed = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=16384,
            r=8,
            p=1,
            dklen=len(expected),
        )
        return hmac.compare_digest(computed, expected)
    except Exception:
        return False


def _public_user(record: dict[str, Any]) -> dict[str, Any]:
    """Strip password_hash before returning user metadata."""
    return {
        "id": record["id"],
        "name": record["name"],
        "email": record["email"],
        "created_at": record["created_at"],
    }


def _init_user_store() -> bool:
    """Initialize PostgreSQL users table if configured; fall back to local JSON store."""
    global _pg_initialized, _use_postgres
    if _pg_initialized:
        return _use_postgres

    with _store_lock:
        if _pg_initialized:
            return _use_postgres

        db_url = get_formatted_database_url()
        if db_url:
            try:
                with psycopg.connect(db_url, autocommit=True, row_factory=dict_row) as conn:
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS users (
                            id TEXT PRIMARY KEY,
                            name TEXT NOT NULL,
                            email TEXT UNIQUE NOT NULL,
                            password_hash TEXT NOT NULL,
                            created_at TEXT NOT NULL
                        )
                        """
                    )
                _use_postgres = True
                _pg_initialized = True
                logger.info("Auth store connected to PostgreSQL 'users' table.")
                return True
            except Exception as exc:
                logger.warning(
                    "PostgreSQL auth store unavailable (%s). Using local JSON user store.",
                    exc,
                )

        _use_postgres = False
        _pg_initialized = True
        return False


def _load_json_users(store_path: Path | None = None) -> dict[str, dict[str, Any]]:
    target = store_path or USERS_STORE_PATH
    if not target.is_file():
        return {}
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def _save_json_users(users: dict[str, dict[str, Any]], store_path: Path | None = None) -> None:
    target = store_path or USERS_STORE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(users, indent=2), encoding="utf-8")


def get_user_by_email(email: str) -> dict[str, Any] | None:
    """Look up a user record (including password_hash) by normalized email."""
    normalized = email.strip().lower()
    if _init_user_store():
        db_url = get_formatted_database_url()
        with psycopg.connect(db_url, autocommit=True, row_factory=dict_row) as conn:
            row = conn.execute(
                "SELECT id, name, email, password_hash, created_at FROM users WHERE email = %s",
                (normalized,),
            ).fetchone()
            return dict(row) if row else None

    with _store_lock:
        users = _load_json_users()
        for record in users.values():
            if record.get("email") == normalized:
                return dict(record)
        return None


def get_user_by_id(user_id: str) -> dict[str, Any] | None:
    """Look up a public user record by user ID."""
    if _init_user_store():
        db_url = get_formatted_database_url()
        with psycopg.connect(db_url, autocommit=True, row_factory=dict_row) as conn:
            row = conn.execute(
                "SELECT id, name, email, created_at FROM users WHERE id = %s",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    with _store_lock:
        users = _load_json_users()
        record = users.get(user_id)
        return _public_user(record) if record else None


def signup_user(name: str, email: str, password: str) -> dict[str, Any]:
    """Register a new user account, raising 409 Conflict if email already exists."""
    normalized_email = email.strip().lower()
    cleaned_name = name.strip()
    user_id = f"usr_{uuid.uuid4().hex[:16]}"
    created_at = datetime.now(timezone.utc).isoformat()
    password_hash = _hash_password(password)

    if _init_user_store():
        db_url = get_formatted_database_url()
        with psycopg.connect(db_url, autocommit=True, row_factory=dict_row) as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE email = %s",
                (normalized_email,),
            ).fetchone()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists.",
                )
            conn.execute(
                """
                INSERT INTO users (id, name, email, password_hash, created_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_id, cleaned_name, normalized_email, password_hash, created_at),
            )
            return {
                "id": user_id,
                "name": cleaned_name,
                "email": normalized_email,
                "created_at": created_at,
            }

    with _store_lock:
        users = _load_json_users()
        if any(rec.get("email") == normalized_email for rec in users.values()):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        record = {
            "id": user_id,
            "name": cleaned_name,
            "email": normalized_email,
            "password_hash": password_hash,
            "created_at": created_at,
        }
        users[user_id] = record
        _save_json_users(users)
        return _public_user(record)


def authenticate_user(email: str, password: str) -> dict[str, Any]:
    """Verify email and password, returning public user profile or raising 401."""
    record = get_user_by_email(email)
    if not record or not _verify_password(password, record.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _public_user(record)


def create_access_token(user: dict[str, Any]) -> tuple[str, int]:
    """Mint a signed HS256 JWT access token and return (token, expires_in_seconds)."""
    expires_delta = timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user["id"],
        "email": user["email"],
        "name": user["name"],
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate an HS256 JWT access token."""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        if not payload.get("sub"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict[str, Any]:
    """FastAPI dependency enforcing valid Bearer JWT authentication on protected routes."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    user = get_user_by_id(str(payload["sub"]))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session is no longer valid. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
