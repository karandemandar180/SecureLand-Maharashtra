import sqlite3
import hashlib
import secrets
import hmac

from pathlib import Path
from datetime import datetime, timezone
from database import get_db_path

DB = Path(get_db_path())

ITERATIONS = 310000

ALLOWED_ROLES = ("Admin", "Collector", "Additional Collector", "SDO", "Tahsildar", "Naib Tahsildar", "Circle Officer", "Talathi", "Citizen", "Auditor")


def get_connection():
    connection = sqlite3.connect(DB, timeout=30)
    connection.execute("PRAGMA busy_timeout=30000")
    return connection


def create_hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS
    )


def init_auth(initial_passwords):

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS auth_credentials (
                role TEXT PRIMARY KEY,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                iterations INTEGER NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        for role in ALLOWED_ROLES:

            if role not in initial_passwords:
                raise ValueError(
                    "Missing initial password for " + role
                )

            existing = connection.execute(
                "SELECT role FROM auth_credentials WHERE role=?",
                (role,)
            ).fetchone()

            if existing is None:

                salt = secrets.token_bytes(16)

                digest = create_hash(
                    initial_passwords[role],
                    salt
                )

                connection.execute("""
                    INSERT INTO auth_credentials
                    (role, salt, password_hash, iterations, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    role,
                    salt.hex(),
                    digest.hex(),
                    ITERATIONS,
                    datetime.now(timezone.utc).isoformat()
                ))


def verify_password(role, password):

    if role not in ALLOWED_ROLES:
        return False

    if not isinstance(password, str):
        return False

    with get_connection() as connection:

        row = connection.execute("""
            SELECT salt, password_hash, iterations
            FROM auth_credentials
            WHERE role=?
        """, (role,)).fetchone()

    if row is None:
        return False

    salt_hex, stored_hash, iterations = row

    try:

        calculated = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations)
        ).hex()

        return hmac.compare_digest(
            calculated,
            stored_hash
        )

    except (ValueError, TypeError):
        return False


def change_password(
    role,
    current_password,
    new_password,
    confirm_password
):

    if role not in ALLOWED_ROLES:
        return False, "Invalid user role."

    if not all(isinstance(value, str) for value in (
        current_password,
        new_password,
        confirm_password
    )):
        return False, "Please enter all password fields."

    if not current_password or not new_password or not confirm_password:
        return False, "All password fields are required."

    if not verify_password(role, current_password):
        return False, "Current password is incorrect."

    if len(new_password) < 8:
        return False, "New password must contain at least 8 characters."

    if new_password != confirm_password:
        return False, "New password and confirmation do not match."

    if hmac.compare_digest(current_password, new_password):
        return False, "New password must be different from current password."

    salt = secrets.token_bytes(16)
    digest = create_hash(new_password, salt)

    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE auth_credentials
            SET salt=?, password_hash=?, iterations=?, updated_at=?
            WHERE role=?
        """, (
            salt.hex(),
            digest.hex(),
            ITERATIONS,
            timestamp,
            role
        ))

        if cursor.rowcount != 1:
            return False, "Password record not found."

        connection.execute("""
            INSERT INTO audit_log
            (actor, action, details, timestamp)
            VALUES (?, ?, ?, ?)
        """, (
            role,
            "PASSWORD_CHANGED",
            "Password changed successfully",
            timestamp
        ))

    return True, "Password changed successfully."
