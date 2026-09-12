"""Reusable FastAPI dependencies for database and authenticated users."""

from __future__ import annotations

from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.core.database import get_db
from backend.app.core.errors import APIError
from backend.app.models import RevokedAccessToken, User

bearer_scheme = HTTPBearer(auto_error=False)
DatabaseSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    if credentials is None:
        raise APIError(401, "not_authenticated", "Authentication is required.")
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["sub", "type", "iss", "aud", "iat", "nbf", "exp", "jti"]},
        )
        user_id = int(payload.get("sub", ""))
        if payload.get("type") != "access": raise ValueError("unexpected token type")
    except (jwt.PyJWTError, TypeError, ValueError) as exc:
        raise APIError(401, "invalid_token", "The access token is invalid or expired.") from exc
    user = db.get(User, user_id)
    if db.get(RevokedAccessToken, str(payload["jti"])) is not None:
        raise APIError(401, "invalid_token", "The access token has been logged out.")
    if user is None or not user.is_active:
        raise APIError(401, "invalid_token", "The account for this token is unavailable.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
