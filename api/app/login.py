from datetime import datetime, timedelta, timezone
from math import ceil

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import LoginFailure, User
from app.security import verify_password

WINDOW = timedelta(minutes=15)
MAX_FAILURES = 5


def authenticate_password(
    session: Session, email: str, password: str, *, admins_only: bool = False
) -> User:
    email = email.strip().lower()
    # PostgreSQL сериализует попытки одного email во всех процессах API.
    session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(email, 0))))
    now = datetime.now(timezone.utc)
    cutoff = now - WINDOW
    active = (LoginFailure.email == email, LoginFailure.created_at > cutoff)
    count, oldest = session.execute(
        select(func.count(), func.min(LoginFailure.created_at)).where(*active)
    ).one()
    if count >= MAX_FAILURES:
        seconds = max(1, ceil((oldest + WINDOW - now).total_seconds()))
        minutes = ceil(seconds / 60)
        raise HTTPException(
            429, f"Слишком много попыток, попробуйте через {minutes} минут",
            headers={"Retry-After": str(seconds)},
        )

    user = session.scalar(select(User).where(func.lower(User.email) == email).with_for_update())
    valid = verify_password(user.password_hash if user else None, password)
    if not valid or user is None or not user.is_active or (admins_only and user.role != "admin"):
        session.execute(delete(LoginFailure).where(
            LoginFailure.email == email, LoginFailure.created_at <= cutoff,
        ))
        session.add(LoginFailure(email=email, created_at=now))
        session.commit()
        raise HTTPException(401, "Неверный email или пароль")
    return user
