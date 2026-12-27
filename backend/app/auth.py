"""Anonymous demo workspaces and explicitly enabled local test identities."""

import hashlib
import os
import re
import secrets
from fastapi import Header, HTTPException, Query, Request, Response, status

LOCAL_AUTH_ENV = "UNSTUCK_LOCAL_AUTH"
HEADER_NAME = "X-User-Id"
TEST_USERS = ("test-user-a", "test-user-b")


def local_stub_enabled() -> bool:
    return os.getenv(LOCAL_AUTH_ENV, "").strip().lower() == "true"


def demo_token(request: Request):
    token = request.cookies.get("unstuck_session", "")
    if os.getenv("DEMO_MODE", "true").lower() == "true" and re.fullmatch("[0-9a-f]{64}", token):
        return token
    return None


def start_session(request: Request, response: Response):
    if os.getenv("DEMO_MODE", "true").lower() != "true":
        raise HTTPException(401, "Anonymous sessions require demo mode.")
    response.headers["Cache-Control"] = "no-store"
    if not demo_token(request):
        response.set_cookie("unstuck_session", secrets.token_hex(32), httponly=True,
                            secure=request.url.hostname not in {"localhost", "127.0.0.1", "::1"},
                            samesite="lax")
    return {"mode": "demo"}


def current_user(request: Request, x_user_id: str | None = Header(default=None, alias=HEADER_NAME),
                 user: str | None = Query(default=None)) -> str:
    token = demo_token(request)
    if token:
        return "guest-" + hashlib.sha256(token.encode()).hexdigest()
    if not local_stub_enabled():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign-in is required.")
    candidate = x_user_id or user
    if candidate not in TEST_USERS:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown test user.")
    return candidate
