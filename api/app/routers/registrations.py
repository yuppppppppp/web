from fastapi import APIRouter
from app.db import SessionDep
from app.registration_service import cancel, register
from app.schemas import ErrorResponse, RegistrationRead

router = APIRouter(prefix='/api/events/{event_id}/registrations', tags=['Записи'])
ERRORS = {code: {'model': ErrorResponse, 'description': text} for code, text in (
    (404, 'Мероприятие, пользователь или активная запись не найдены'),
    (409, 'Запись закрыта, мест нет или мероприятие началось'), (422, 'Некорректный номер'))}


@router.post('/{user_id}', response_model=RegistrationRead, status_code=201,
             summary='Записать студента (временный путь до появления входа)', responses=ERRORS)
def create_registration(event_id: int, user_id: int, session: SessionDep):
    registration = register(session, event_id, user_id)
    session.commit()
    return registration


@router.delete('/{user_id}', status_code=204, summary='Отменить запись до начала (BR-5)', responses=ERRORS)
def cancel_registration(event_id: int, user_id: int, session: SessionDep):
    """Сохраняет историю: меняет статус, физически строку не удаляет."""
    cancel(session, event_id, user_id)
    session.commit()
