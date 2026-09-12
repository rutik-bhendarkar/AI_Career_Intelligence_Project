"""Authentication operations kept independent from HTTP routes."""

from __future__ import annotations

from datetime import datetime, timezone

import jwt

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.core.errors import APIError
from backend.app.models import Profile, RevokedAccessToken, User
from backend.app.schemas.user import ProfileUpdate, UserCreate
from backend.app.utils.security import create_access_token, hash_password, verify_password


class AuthService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def register(self, payload: UserCreate) -> User:
        email = payload.email.lower()
        if self.db.scalar(select(User).where(User.email == email)):
            raise APIError(409, "email_in_use", "An account with this email already exists.")
        user = User(email=email, password_hash=hash_password(payload.password), full_name=payload.full_name.strip())
        user.profile = Profile()
        try:
            # The database constraint remains the authority when two identical
            # registrations race each other.
            with self.db.begin_nested():
                self.db.add(user)
                self.db.flush()
        except IntegrityError as exc:
            raise APIError(409, "email_in_use", "An account with this email already exists.") from exc
        return user

    def login(self, email: str, password: str) -> tuple[User, str]:
        user = self.db.scalar(select(User).where(User.email == email.lower()))
        if user is None or not verify_password(password, user.password_hash):
            raise APIError(401, "invalid_credentials", "Email or password is incorrect.")
        if not user.is_active:
            raise APIError(403, "inactive_account", "This account is inactive.")
        token = create_access_token(
            user_id=user.id,
            secret=self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm,
            issuer=self.settings.jwt_issuer,
            audience=self.settings.jwt_audience,
            expires_minutes=self.settings.access_token_expire_minutes,
        )
        user.last_login_at = datetime.now(timezone.utc)
        self.db.flush()
        return user, token

    def update_profile(self, user: User, payload: ProfileUpdate) -> Profile:
        profile = user.profile or Profile(user=user)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(profile, field, value)
        self.db.add(profile)
        self.db.flush()
        return profile

    def logout(self, user: User, token: str) -> None:
        """Revoke this access token until its signed expiry time."""
        try:
            payload = jwt.decode(
                token, self.settings.jwt_secret_key, algorithms=[self.settings.jwt_algorithm],
                audience=self.settings.jwt_audience, issuer=self.settings.jwt_issuer,
            )
            jti = str(payload["jti"])
            expires_at = datetime.fromtimestamp(int(payload["exp"]), tz=timezone.utc)
        except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
            raise APIError(401, "invalid_token", "The access token is invalid or expired.") from exc
        if self.db.get(RevokedAccessToken, jti) is None:
            self.db.add(RevokedAccessToken(jti=jti, user_id=user.id, expires_at=expires_at, revoked_at=datetime.now(timezone.utc)))
            self.db.flush()
