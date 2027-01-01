import os
import re
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text

from .db import transaction
from .models import User
from .schemas import Credentials, Profile, Token

router = APIRouter(prefix="/api/auth")
bearer = HTTPBearer(auto_error=False)
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_hex(32))


def signing_key():
    key = os.getenv("JWT_SECRET", "")
    if not re.fullmatch("[0-9a-f]{64}", key) or len(set(key)) < 12 or key[:32] == key[32:]:
        raise RuntimeError("Generate a fresh JWT signing key using scripts/setup.py")
    return bytes.fromhex(key)


def unauthorized():
    return HTTPException(401, headers={"WWW-Authenticate": "Bearer"})


@router.post("/register")
def register(data: Credentials):
    owner = uuid4()
    digest = hasher.hash(data.password.get_secret_value())
    with transaction(owner) as session:
        # A duplicate must never update the original account or allocate more credits.
        session.execute(text("""
            INSERT INTO users(id,email,password_hash) VALUES (:id,:email,:hash)
            ON CONFLICT (email) DO NOTHING
        """), {"id": owner, "email": data.email, "hash": digest})
    return {"message": "Sign in to continue"}


@router.post("/login", response_model=Token)
def login(data: Credentials):
    with transaction() as session:
        row = session.execute(text("SELECT * FROM public.login_record(:email)"),
                              {"email": data.email}).one_or_none()
    try:
        hasher.verify(row.password_hash if row else dummy_hash, data.password.get_secret_value())
    except VerificationError:
        raise unauthorized() from None
    if not row:
        raise unauthorized()
    now = datetime.now(UTC)
    claims = {"sub": str(row.id), "iat": now, "exp": now + timedelta(minutes=15),
              "iss": "forge", "aud": "studio"}
    return Token(access_token=jwt.encode(claims, signing_key(), algorithm="HS256"))


def current_user(request: Request, auth: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not auth or len(request.headers.getlist("authorization")) != 1 or len(auth.credentials) > 2048:
        raise unauthorized()
    try:
        claims = jwt.decode(auth.credentials, signing_key(), algorithms=["HS256"],
                            audience="studio", issuer="forge",
                            options={"require": ["sub", "iat", "exp"]})
        owner = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        raise unauthorized() from None
    with transaction(owner) as session:
        user = session.execute(select(User.id, User.email, User.role).where(User.id == owner)).one_or_none()
        if user is None:
            raise unauthorized()
        return user


def require_admin(user=Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403)
    return user


@router.get("/me", response_model=Profile)
def me(user=Depends(current_user)):
    return user
