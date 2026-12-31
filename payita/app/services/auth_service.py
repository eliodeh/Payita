"""Authentication business logic: registration, credential checks, tokens."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin


class EmailAlreadyRegisteredError(Exception):
    """Raised when a registration uses an email that already exists."""


def register_user(db: Session, user_in: UserCreate) -> User:
    """Create a new user with an Argon2-hashed password.

    Raises EmailAlreadyRegisteredError if the email is already in use.
    """
    existing = db.scalar(select(User).where(User.email == user_in.email))
    if existing is not None:
        raise EmailAlreadyRegisteredError("Email already registered")

    user = User(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, login: UserLogin) -> User | None:
    """Return the user if email/password are valid, otherwise None."""
    user = db.scalar(select(User).where(User.email == login.email))
    if user is None:
        return None
    if not verify_password(login.password, user.hashed_password):
        return None
    if not user.is_active:
        return None
    return user


def create_tokens_for_user(user: User) -> dict[str, str]:
    """Build the OAuth2-style token response for an authenticated user."""
    access_token = create_access_token(subject=user.id)
    return {"access_token": access_token, "token_type": "bearer"}
