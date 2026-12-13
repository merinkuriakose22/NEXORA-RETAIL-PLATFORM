
from __future__ import annotations

import hashlib
import hmac
import secrets
import logging
import re

from typing import Literal, Any

try:
    from redis.asyncio import Redis
except ImportError:
    Redis = Any

from backend.config import settings
from backend import integrations


logger = logging.getLogger(__name__)


# ============================================================
# OTP CONFIGURATION
# ============================================================

OTP_LENGTH = 6
OTP_EXPIRY_SECONDS = settings.otp_ttl_seconds
MAX_OTP_ATTEMPTS = 5
VERIFICATION_TOKEN_EXPIRY_SECONDS = 900

OTP_PURPOSES = {
    "reservation",
    "exchange",
    "pickup",
}


# ============================================================
# VALIDATION
# ============================================================

def validate_mobile_number(mobile_number: str) -> str:
    """Validate and normalize an international mobile number."""

    mobile_number = (
        mobile_number.strip()
        .replace(" ", "")
        .replace("-", "")
    )

    if not re.fullmatch(r"\+[1-9]\d{7,14}", mobile_number):
        raise ValueError(
            "Invalid mobile number. Use international format, "
            "for example +919876543210"
        )

    return mobile_number


def validate_purpose(
    purpose: str,
) -> Literal["reservation", "exchange", "pickup"]:

    if purpose not in OTP_PURPOSES:
        raise ValueError("Invalid OTP purpose")

    return purpose  # type: ignore[return-value]


# ============================================================
# REDIS CONNECTION
# ============================================================

def get_redis() -> Redis:
    """Return the currently configured Redis connection."""

    redis = integrations.redis_client

    if redis is None:
        raise RuntimeError(
            "Redis is unavailable. OTP verification requires Redis."
        )

    return redis


# ============================================================
# HASHING
# ============================================================

def hash_otp(
    mobile_number: str,
    purpose: str,
    otp: str,
) -> str:
    """
    Hash OTP using HMAC-SHA256.

    APP_SECRET must be a long, randomly generated secret.
    """

    secret = settings.app_secret

    message = (
        f"{mobile_number}:{purpose}:{otp}"
    ).encode()

    return hmac.new(
        secret.encode(),
        message,
        hashlib.sha256,
    ).hexdigest()


def hash_verification_token(token: str) -> str:
    """Hash verification token before storing it."""

    return hashlib.sha256(
        token.encode()
    ).hexdigest()


# ============================================================
# OTP DELIVERY
# ============================================================

async def deliver_otp(
    mobile_number: str,
    otp: str,
) -> None:
    """
    Deliver OTP.

    Console delivery is intended only for local development.
    Production requires a real SMS provider.
    """

    delivery_mode = settings.otp_mode.lower()

    if delivery_mode == "console":

        logger.warning(
            "DEVELOPMENT OTP for %s: %s",
            mobile_number,
            otp,
        )

        return

    if delivery_mode == "sms":

        raise NotImplementedError(
            "SMS provider integration is not configured"
        )

    raise RuntimeError(
        f"Unsupported OTP delivery mode: {delivery_mode}"
    )


# ============================================================
# REQUEST OTP
# ============================================================

async def request_otp(
    mobile_number: str,
    purpose: str,
) -> dict:
    """
    Generate and deliver OTP.

    OTP is valid for configured expiry duration.
    """

    mobile_number = validate_mobile_number(mobile_number)
    purpose = validate_purpose(purpose)

    redis = get_redis()

    otp = (
        f"{secrets.randbelow(10 ** OTP_LENGTH):0{OTP_LENGTH}d}"
    )

    otp_hash = hash_otp(
        mobile_number,
        purpose,
        otp,
    )

    otp_key = f"otp:{purpose}:{mobile_number}"
    attempts_key = f"otp_attempts:{purpose}:{mobile_number}"

    # Replace previous OTP and reset attempts atomically.
    pipeline = redis.pipeline(transaction=True)

    pipeline.set(
        otp_key,
        otp_hash,
        ex=OTP_EXPIRY_SECONDS,
    )

    pipeline.delete(attempts_key)

    await pipeline.execute()

    try:

        await deliver_otp(
            mobile_number,
            otp,
        )

    except Exception:

        await redis.delete(otp_key)
        raise

    return {
        "success": True,
        "message": "OTP sent successfully",
        "expires_in_seconds": OTP_EXPIRY_SECONDS,
    }


# ============================================================
# VERIFY OTP
# ============================================================

async def verify_otp(
    mobile_number: str,
    purpose: str,
    otp: str,
) -> dict:
    """
    Verify OTP and issue a short-lived verification token.

    OTP is single-use.
    """

    mobile_number = validate_mobile_number(mobile_number)
    purpose = validate_purpose(purpose)

    if not re.fullmatch(r"\d{6}", otp):
        raise ValueError(
            "OTP must contain exactly six digits"
        )

    redis = get_redis()

    otp_key = f"otp:{purpose}:{mobile_number}"
    attempts_key = f"otp_attempts:{purpose}:{mobile_number}"

    # Atomic verification prevents concurrent reuse and
    # bypassing the maximum attempt limit.
    lua_script = """
    local stored_hash = redis.call('GET', KEYS[1])

    if not stored_hash then
        return -1
    end

    local attempts = tonumber(redis.call('GET', KEYS[2]) or '0')

    if attempts >= tonumber(ARGV[2]) then
        redis.call('DEL', KEYS[1])
        return -2
    end

    if stored_hash ~= ARGV[1] then
        attempts = redis.call('INCR', KEYS[2])
        redis.call('EXPIRE', KEYS[2], tonumber(ARGV[3]))

        if attempts >= tonumber(ARGV[2]) then
            redis.call('DEL', KEYS[1])
            return -2
        end

        return -3
    end

    redis.call('DEL', KEYS[1])
    redis.call('DEL', KEYS[2])

    return 1
    """

    expected_hash = hash_otp(
        mobile_number,
        purpose,
        otp,
    )

    result = await redis.eval(
        lua_script,
        2,
        otp_key,
        attempts_key,
        expected_hash,
        MAX_OTP_ATTEMPTS,
        OTP_EXPIRY_SECONDS,
    )

    if result == -1:
        raise ValueError(
            "OTP expired or not requested"
        )

    if result == -2:
        raise ValueError(
            "Maximum OTP attempts exceeded"
        )

    if result == -3:
        raise ValueError(
            "Incorrect OTP"
        )

    if result != 1:
        raise RuntimeError(
            "Unexpected OTP verification result"
        )

    # Generate opaque verification token.
    token = secrets.token_urlsafe(32)

    token_hash = hash_verification_token(token)

    token_key = (
        f"verification:{purpose}:{token_hash}"
    )

    await redis.set(
        token_key,
        mobile_number,
        ex=VERIFICATION_TOKEN_EXPIRY_SECONDS,
    )

    return {
        "success": True,
        "message": "Mobile number verified",
        "verification_token": token,
        "expires_in_seconds": VERIFICATION_TOKEN_EXPIRY_SECONDS,
    }


# ============================================================
# VALIDATE VERIFICATION TOKEN
# ============================================================

async def validate_verification_token(
    mobile_number: str,
    purpose: str,
    verification_token: str,
    consume: bool = False,
) -> bool:
    """
    Validate customer verification token.

    consume=False:
        Validate without consuming token.

    consume=True:
        Atomically validate and consume token.

    Important:
    Token consumption must be coordinated with the
    corresponding business transaction.
    """

    mobile_number = validate_mobile_number(mobile_number)
    purpose = validate_purpose(purpose)

    if not verification_token:
        return False

    redis = get_redis()

    token_hash = hash_verification_token(
        verification_token
    )

    token_key = (
        f"verification:{purpose}:{token_hash}"
    )

    if consume:

        # Atomic compare-and-delete.
        lua_script = """
        local stored_mobile = redis.call('GET', KEYS[1])

        if stored_mobile == ARGV[1] then
            redis.call('DEL', KEYS[1])
            return 1
        end

        return 0
        """

        result = await redis.eval(
            lua_script,
            1,
            token_key,
            mobile_number,
        )

        return result == 1

    stored_mobile = await redis.get(token_key)

    return stored_mobile == mobile_number


# ============================================================
# REVOKE VERIFICATION TOKEN
# ============================================================

async def revoke_verification_token(
    verification_token: str,
    purpose: str,
) -> None:
    """Revoke customer verification token."""

    purpose = validate_purpose(purpose)

    if not verification_token:
        return

    redis = get_redis()

    token_hash = hash_verification_token(
        verification_token
    )

    token_key = (
        f"verification:{purpose}:{token_hash}"
    )

    await redis.delete(token_key)
