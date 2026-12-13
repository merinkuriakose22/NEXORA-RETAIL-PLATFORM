
import json
import re
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database import Base, engine, get_db
from backend.models import User
from backend.integrations import redis_client
from backend.security import (
    generate_token,
    hash_token,
    hash_password,
    verify_password,
    verify_staff_key,
)


router = APIRouter(prefix="/api/auth", tags=["Authentication"])

SESSION_TTL = 60 * 60 * 24  # 24 hours

# Ensure the users table exists.
Base.metadata.create_all(bind=engine)


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


class StaffCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["worker", "supervisor"]


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=1, max_length=128)


def clean_username(username: str) -> str:
    username = username.strip().lower()

    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", username):
        raise HTTPException(
            status_code=400,
            detail="Username must contain 3-32 letters, numbers, dots, underscores or hyphens.",
        )

    return username


def create_user(
    username: str,
    password: str,
    role: str,
    db: Session,
):
    username = clean_username(username)

    existing = db.query(User).filter(
        User.username == username
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Username already exists.",
        )

    user = User(
        username=username,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def user_response(user: User):
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active,
    }


@router.post("/register")
def register_customer(
    data: RegisterRequest,
    db: Session = Depends(get_db),
):
    user = create_user(
        data.username,
        data.password,
        "customer",
        db,
    )

    return {
        "message": "Customer account created successfully.",
        "user": user_response(user),
    }


@router.post("/staff/create-account")
def create_staff_account(
    data: StaffCreateRequest,
    staff_key: str | None = Header(
        default=None,
        alias="X-Staff-Key",
    ),
    db: Session = Depends(get_db),
):
    if not verify_staff_key(staff_key):
        raise HTTPException(
            status_code=403,
            detail="Authorised staff access required.",
        )

    user = create_user(
        data.username,
        data.password,
        data.role,
        db,
    )

    return {
        "message": f"{data.role.title()} account created successfully.",
        "user": user_response(user),
    }


@router.post("/login")
async def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
):
    if redis_client is None:
        raise HTTPException(
            status_code=503,
            detail="Session service unavailable. Check Redis.",
        )

    username = clean_username(data.username)

    user = db.query(User).filter(
        User.username == username
    ).first()

    if (
        user is None
        or not user.is_active
        or not verify_password(data.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password.",
        )

    token = generate_token()

    session_key = "auth:session:" + hash_token(token)

    session_data = {
        "user_id": user.id,
    }

    await redis_client.set(
        session_key,
        json.dumps(session_data),
        ex=SESSION_TTL,
    )

    return {
        "message": "Login successful.",
        "access_token": token,
        "token_type": "bearer",
        "expires_in": SESSION_TTL,
        "user": user_response(user),
    }


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if redis_client is None:
        raise HTTPException(
            status_code=503,
            detail="Session service unavailable.",
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Login required.",
        )

    token = authorization[7:].strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Invalid session.",
        )

    session_key = "auth:session:" + hash_token(token)

    session_data = await redis_client.get(session_key)

    if not session_data:
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please login again.",
        )

    try:
        user_id = json.loads(session_data)["user_id"]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid session.",
        )

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        await redis_client.delete(session_key)
        raise HTTPException(
            status_code=401,
            detail="Account unavailable.",
        )

    return user


@router.get("/me")
async def current_account(
    user: User = Depends(get_current_user),
):
    return {
        "user": user_response(user),
    }


@router.post("/logout")
async def logout(
    authorization: str | None = Header(default=None),
):
    if redis_client is None:
        raise HTTPException(
            status_code=503,
            detail="Session service unavailable.",
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Login required.",
        )

    token = authorization[7:].strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Invalid session.",
        )

    session_key = "auth:session:" + hash_token(token)

    await redis_client.delete(session_key)

    return {
        "message": "Logged out successfully.",
    }
