
import json
import re
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from backend.database import Base, engine, get_db
from backend.models import User
from backend.config import settings
from backend import integrations

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
password_hasher = PasswordHash.recommended()

# Create only the authentication table. Existing tables are preserved.
User.__table__.create(bind=engine, checkfirst=True)


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


class StaffCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    role: str


class LoginRequest(BaseModel):
    username: str
    password: str


def clean_username(username: str) -> str:
    username = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", username):
        raise HTTPException(
            status_code=400,
            detail="Username must be 3-32 characters: letters, numbers, _, . or -",
        )
    return username


def redis():
    client = integrations.redis_client
    if client is None:
        raise HTTPException(
            status_code=503,
            detail="Login service unavailable. Check Redis connection.",
        )
    return client


def public_user(user: User):
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
    }


def create_account(db: Session, username: str, password: str, role: str):
    username = clean_username(username)

    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="Username already exists")

    user = User(
        username=username,
        password_hash=password_hasher.hash(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    user = create_account(db, data.username, data.password, "customer")
    return {"message": "Account created", "user": public_user(user)}


@router.post("/staff/create-account")
def create_staff_account(
    data: StaffCreateRequest,
    x_staff_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if not x_staff_key or not secrets.compare_digest(
        x_staff_key, settings.staff_api_key
    ):
        raise HTTPException(status_code=403, detail="Staff authorisation failed")

    role = data.role.strip().lower()
    if role not in ("worker", "supervisor"):
        raise HTTPException(status_code=400, detail="Role must be worker or supervisor")

    user = create_account(db, data.username, data.password, role)
    return {"message": "Staff account created", "user": public_user(user)}


@router.post("/login")
async def login(data: LoginRequest, db: Session = Depends(get_db)):
    username = clean_username(data.username)
    user = db.query(User).filter(User.username == username).first()

    if (
        user is None
        or not user.is_active
        or not password_hasher.verify(data.password, user.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    client = redis()
    token = secrets.token_urlsafe(32)

    await client.setex(
        f"auth_session:{token}",
        86400,
        json.dumps({"user_id": user.id}),
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": public_user(user),
    }


async def current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Please log in")

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Invalid session")

    client = redis()
    session_data = await client.get(f"auth_session:{token}")

    if not session_data:
        raise HTTPException(status_code=401, detail="Session expired. Log in again.")

    try:
        user_id = json.loads(session_data)["user_id"]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid session")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Account unavailable")

    return user


@router.get("/me")
async def me(user: User = Depends(current_user)):
    return {"user": public_user(user)}


@router.post("/logout")
async def logout(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        return {"message": "Logged out"}

    token = authorization.split(" ", 1)[1].strip()
    if token:
        await redis().delete(f"auth_session:{token}")

    return {"message": "Logged out"}
