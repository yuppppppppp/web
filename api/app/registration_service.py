"""Изменения записей сериализуются блокировкой мероприятия (BR-2/3/5)."""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Event, Registration, User


def locked_event(session: Session, event_id: int) -> Event:
    event = session.scalar(select(Event).where(Event.id == event_id).with_for_update())
    if event is None:
        raise HTTPException(404, 'Мероприятие не найдено')
    return event


def register(session: Session, event_id: int, user_id: int) -> Registration:
    event = locked_event(session, event_id)
    if session.get(User, user_id) is None:
        raise HTTPException(404, 'Пользователь не найден')
    if event.status != 'published' or event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, 'Запись закрыта: мероприятие не опубликовано или уже началось')
    active = session.scalar(select(Registration).where(
        Registration.event_id == event_id, Registration.user_id == user_id, Registration.status == 'active'))
    if active is not None:
        raise HTTPException(409, 'Вы уже записаны')
    count = session.scalar(select(func.count()).select_from(Registration).where(
        Registration.event_id == event_id, Registration.status == 'active'))
    if count >= event.capacity:
        raise HTTPException(409, 'Свободных мест нет')
    registration = Registration(event_id=event_id, user_id=user_id)
    session.add(registration)
    session.flush()
    return registration


def cancel(session: Session, event_id: int, user_id: int) -> Registration:
    event = locked_event(session, event_id)
    registration = session.scalar(select(Registration).where(
        Registration.event_id == event_id, Registration.user_id == user_id, Registration.status == 'active'))
    if registration is None:
        raise HTTPException(404, 'Активная запись не найдена')
    if event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, 'Мероприятие уже началось')
    registration.status = 'cancelled'
    session.flush()
    return registration
