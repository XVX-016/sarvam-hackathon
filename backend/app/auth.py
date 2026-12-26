"""Temporary stub sign-in for local work only.

Real sign-in will replace this module. Set UNSTUCK_LOCAL_AUTH=true for local
tests and local runs. Without it every protected route returns 401.

The caller names a test user with the X-User-Id header, or with the `user`
query parameter for plain download links in local browser tests. Both are
rejected unless the local flag is on.
"""

import os
from fastapi import Header, HTTPException, Query, status

LOCAL_AUTH_ENV = "UNSTUCK_LOCAL_AUTH"
HEADER_NAME = "X-User-Id"
TEST_USERS = ("test-user-a", "test-user-b")


def local_stub_enabled() -> bool:
    return os.getenv(LOCAL_AUTH_ENV, "").strip().lower() == "true"


def current_user(x_user_id: str | None = Header(default=None, alias=HEADER_NAME),
                 user: str | None = Query(default=None)) -> str:
    if not local_stub_enabled():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign-in is required.")
    candidate = x_user_id or user
    if candidate not in TEST_USERS:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown test user.")
    return candidate
