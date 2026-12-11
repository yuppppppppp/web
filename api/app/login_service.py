"""Ограничение входа хранится в PostgreSQL и действует между процессами API."""
import math
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, text

from app.models import LoginAttempt, User
from app.security import verify_password


def authenticate(session, email: str, password: str) -> User:
    email = email.strip().lower()
    # Сериализует попытки одного email, в том числе ещё не существующего пользователя.
    session.execute(text('SELECT pg_advisory_xact_lock(hashtextextended(:email, 0))'), {'email': email})
    now = datetime.now(timezone.utc)
    count, first = session.execute(select(func.count(), func.min(LoginAttempt.attempted_at)).where(
        LoginAttempt.email == email, LoginAttempt.attempted_at >= now - timedelta(minutes=15))).one()
    if count >= 5:
        seconds = max(1, math.ceil((first + timedelta(minutes=15) - now).total_seconds()))
        raise HTTPException(429, f'Слишком много попыток, попробуйте через {math.ceil(seconds / 60)} минут',
                            headers={'Retry-After': str(seconds)})
    user = session.scalar(select(User).where(func.lower(User.email) == email).with_for_update())
    valid = verify_password(user.password_hash if user else None, password)
    if not valid or user is None or not user.is_active:
        session.add(LoginAttempt(email=email, attempted_at=now))
        session.commit()  # Ошибка HTTP не должна откатить запись неудачной попытки.
        raise HTTPException(401, 'Неверный email или пароль')
    return user
