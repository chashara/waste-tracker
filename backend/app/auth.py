import hashlib
import hmac
import os
import time
from collections import defaultdict
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/auth", tags=["auth"])

TOKEN_LIFETIME = 12 * 60 * 60  # a login lasts 12 hours
MAX_FAILED_LOGINS = 5  # per minute
_failed: dict = defaultdict(list)


def _password() -> str:
    return os.getenv("ADMIN_PASSWORD", "")


def _signature(expires: str) -> str:
    # The signing key is derived from the password, so changing the password logs everyone out
    key = hashlib.sha256(("waste-tracker:" + _password()).encode()).digest()
    return hmac.new(key, expires.encode(), hashlib.sha256).hexdigest()


def make_token(now: Optional[float] = None) -> str:
    expires = str(int((now or time.time()) + TOKEN_LIFETIME))
    return f"{expires}.{_signature(expires)}"


def is_valid_token(token: str) -> bool:
    try:
        expires, signature = token.split(".")
        expired = int(expires) < time.time()
    except ValueError:
        return False
    return hmac.compare_digest(signature, _signature(expires)) and not expired


def require_admin(authorization: Optional[str] = Header(default=None)) -> None:
    """Dependency for the endpoints that only a logged-in admin may call."""
    if not _password():
        raise HTTPException(status_code=503, detail="Admin login is not set up on the server.")
    token = authorization[7:] if authorization and authorization.lower().startswith("bearer ") else ""
    if not is_valid_token(token):
        raise HTTPException(status_code=401, detail="Please log in.")


class LoginIn(BaseModel):
    password: str


class TokenOut(BaseModel):
    token: str


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request):
    if not _password():
        raise HTTPException(status_code=503, detail="Admin login is not set up on the server.")

    # Allow only a few wrong guesses per minute
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    _failed[ip] = [t for t in _failed[ip] if now - t < 60]
    if len(_failed[ip]) >= MAX_FAILED_LOGINS:
        raise HTTPException(status_code=429, detail="Too many attempts. Wait a minute and try again.")

    if not hmac.compare_digest(payload.password.encode(), _password().encode()):
        _failed[ip].append(now)
        raise HTTPException(status_code=401, detail="Wrong password.")

    return TokenOut(token=make_token())