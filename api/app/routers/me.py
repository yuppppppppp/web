from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.auth import CurrentUser
from app.db import SessionDep
from app.models import Event, Registration
from app.schemas import ErrorResponse, MyRegistration

router = APIRouter(prefix='/api/me', tags=['Мои записи'])


@router.get('/registrations', response_model=list[MyRegistration], summary='Мои активные записи',
            responses={401: {'model': ErrorResponse, 'description': 'Не выполнен вход'}})
def my_registrations(user: CurrentUser, session: SessionDep):
    """Один SELECT списка с JOIN мероприятия, клуба и аудитории; без N+1."""
    rows = session.scalars(select(Registration).join(Registration.event).where(
        Registration.user_id == user.id, Registration.status == 'active').options(
            joinedload(Registration.event).joinedload(Event.club),
            joinedload(Registration.event).joinedload(Event.room),
        ).order_by(Event.starts_at, Registration.id)).all()
    return [dict(registration_id=r.id, event_id=r.event_id, title=r.event.title,
                 starts_at=r.event.starts_at, ends_at=r.event.ends_at,
                 club=r.event.club, room=r.event.room) for r in rows]
