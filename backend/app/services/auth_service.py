
import os
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pwdlib import PasswordHash
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth_schema import RegisterRequest


password_hasher = PasswordHash.recommended()

ALGORITHM = "HS256"
TOKEN_ISSUER = "job-overnight"
TOKEN_AUDIENCE = "job-overnight-api"

# Used to reduce timing differences for unknown accounts.
DUMMY_HASH = password_hasher.hash(
    "dummy-password-not-used-for-authentication"
)


class EmailAlreadyExistsError(Exception):
    pass


def get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET_KEY")

    if not secret or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must contain at least 32 characters"
        )

    return secret


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    password: str,
    hashed_password: str
) -> bool:
    return password_hasher.verify(
        password,
        hashed_password
    )


def create_access_token(user_id: UUID) -> str:
    now = datetime.now(timezone.utc)

    expire_minutes = int(
        os.getenv(
            "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
            "60"
        )
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE,
        "type": "access",
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> UUID:
    payload = jwt.decode(
        token,
        get_jwt_secret(),
        algorithms=[ALGORITHM],
        issuer=TOKEN_ISSUER,
        audience=TOKEN_AUDIENCE,
        options={
            "require": [
                "sub", "exp", "iat", "iss", "aud", "type"
            ]
        },
    )

    if payload["type"] != "access":
        raise jwt.InvalidTokenError("Invalid token type")

    return UUID(payload["sub"])


class AuthService:

    def __init__(self, db: Session):
        self.db = db

    def register(self, data: RegisterRequest) -> User:
        email = str(data.email).strip().lower()

        existing_user = self.db.scalar(
            select(User).where(
                func.lower(User.email) == email
            )
        )

        if existing_user:
            raise EmailAlreadyExistsError()

        user = User(
            name=data.name.strip(),
            email=email,
            password_hash=hash_password(data.password)
        )

        try:
            with self.db.begin_nested():
                self.db.add(user)
                self.db.flush()

        except IntegrityError as error:
            existing_user = self.db.scalar(
                select(User).where(
                    func.lower(User.email) == email
                )
            )

            if existing_user:
                raise EmailAlreadyExistsError() from error

            raise

        return user

    def authenticate(
        self,
        email: str,
        password: str
    ) -> User | None:

        user = self.db.scalar(
            select(User).where(
                func.lower(User.email)
                == email.strip().lower()
            )
        )

        stored_hash = (
            user.password_hash
            if user and user.password_hash
            else DUMMY_HASH
        )

        valid_password = verify_password(
            password,
            stored_hash
        )

        if not user or not user.password_hash:
            return None

        if not valid_password:
            return None

        return user
