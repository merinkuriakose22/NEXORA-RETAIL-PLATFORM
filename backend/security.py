
import hashlib
import hmac
import re
import secrets

from pwdlib import PasswordHash

from backend.config import settings


password_hasher = PasswordHash.recommended()


def normalize_phone(phone: str) -> str:
    phone = re.sub(r"[\s()-]", "", phone.strip())

    if not re.fullmatch(r"\+[1-9]\d{7,14}", phone):
        raise ValueError("Use international phone format")

    return phone


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hasher.verify(password, hashed_password)
    except Exception:
        return False


def verify_staff_key(key: str | None) -> bool:
    if not key:
        return False

    return hmac.compare_digest(
        key,
        settings.staff_api_key
    )


def generate_token() -> str:
    return secrets.token_urlsafe(32)
