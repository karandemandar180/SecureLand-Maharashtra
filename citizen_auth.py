
"""
SecureLand Maharashtra
Individual Citizen Authentication Module
"""

import os
import re
import hmac
import hashlib
import sqlite3
import uuid

from datetime import datetime, timezone
from database import get_db_path

ITERATIONS = 600_000


def _connect():
    conn = sqlite3.connect(get_db_path(), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_citizen_auth():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS citizen_users (
                user_id TEXT PRIMARY KEY,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def validate_username(username):
    username = str(username or "").strip()

    if not re.fullmatch(r"[A-Za-z0-9_.-]{4,30}", username):
        return False, "Username must contain 4–30 letters, numbers, dot, underscore or hyphen."

    return True, ""


def validate_password(password):
    password = str(password or "")

    if len(password) < 12:
        return False, "Password must contain at least 12 characters."
    if not any(c.isupper() for c in password):
        return False, "Include at least one uppercase letter."
    if not any(c.islower() for c in password):
        return False, "Include at least one lowercase letter."
    if not any(c.isdigit() for c in password):
        return False, "Include at least one number."
    if not any(not c.isalnum() for c in password):
        return False, "Include at least one special character."

    return True, ""


def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS
    ).hex()


def register_citizen(username, display_name, password):
    init_citizen_auth()

    username = str(username or "").strip()
    display_name = str(display_name or "").strip()
    password = str(password or "")

    valid, message = validate_username(username)
    if not valid:
        return {"success": False, "message": message}

    if not display_name or len(display_name) > 100:
        return {"success": False, "message": "Enter a valid name (maximum 100 characters)."}

    valid, message = validate_password(password)
    if not valid:
        return {"success": False, "message": message}

    salt = os.urandom(32)
    password_hash = _hash_password(password, salt)

    try:
        with _connect() as conn:
            conn.execute("""
                INSERT INTO citizen_users (
                    user_id, username, display_name,
                    password_hash, password_salt,
                    is_active, created_at
                )
                VALUES (?, ?, ?, ?, ?, 1, ?)
            """, (
                str(uuid.uuid4()),
                username,
                display_name,
                password_hash,
                salt.hex(),
                datetime.now(timezone.utc).isoformat()
            ))
            conn.commit()

        return {
            "success": True,
            "message": "Citizen account created successfully.",
            "username": username
        }

    except sqlite3.IntegrityError:
        return {"success": False, "message": "This username is already registered."}

    except Exception:
        return {"success": False, "message": "Account creation failed. Please contact Admin."}


def authenticate_citizen(username, password):
    init_citizen_auth()

    username = str(username or "").strip()
    password = str(password or "")

    if not username or not password:
        return {"success": False, "message": "Enter username and password."}

    try:
        with _connect() as conn:
            user = conn.execute("""
                SELECT user_id, username, display_name,
                       password_hash, password_salt, is_active
                FROM citizen_users
                WHERE username = ? COLLATE NOCASE
                LIMIT 1
            """, (username,)).fetchone()

        if not user or user["is_active"] != 1:
            return {"success": False, "message": "Invalid username or password."}

        salt = bytes.fromhex(user["password_salt"])
        calculated_hash = _hash_password(password, salt)

        if not hmac.compare_digest(calculated_hash, user["password_hash"]):
            return {"success": False, "message": "Invalid username or password."}

        return {
            "success": True,
            "user_id": user["user_id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "role": "Citizen"
        }

    except Exception:
        return {"success": False, "message": "Login could not be completed."}


def get_citizen_account_count():
    init_citizen_auth()

    with _connect() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total
            FROM citizen_users
            WHERE is_active = 1
        """).fetchone()

    return int(row["total"])
