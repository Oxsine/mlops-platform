"""Authentication API."""

import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_password_hash, verify_password
from app.database import get_db
from app.models.user import User
from app.schemas.auth import Token, UserCreate, UserLogin

router = APIRouter()


def _synthetic_email(username: str) -> str:
    """Уникальное внутреннее значение email, если пользователь не указал почту."""
    safe = re.sub(r"[^a-zA-Z0-9._+-]", "_", username.strip())[:200] or "user"
    return f"{safe}@user.local"


@router.post("/register", response_model=Token)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    effective_email = (
        str(user_data.email).strip() if user_data.email else _synthetic_email(user_data.username)
    )
    if db.query(User).filter(User.email == effective_email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=effective_email,
        username=user_data.username,
        hashed_password=get_password_hash(user_data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(data={"sub": user.id})
    return Token(access_token=token)


@router.post("/login", response_model=Token)
def login(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == user_data.username).first()
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(data={"sub": user.id})
    return Token(access_token=token)
