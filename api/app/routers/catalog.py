from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from uuid import uuid4

from app.db import SessionDep
from app.schemas import Club, ClubCreate, ErrorResponse, Room
from app.models import Event
from app.models import Club as ClubModel
from app.models import Room as RoomModel

router = APIRouter(prefix="/api", tags=["Справочники"])

CLUB_ERRORS = {
    404: {"model": ErrorResponse, "description": "Клуб не найден"},
    409: {"model": ErrorResponse, "description": "Название занято или есть мероприятия"},
    422: {"model": ErrorResponse, "description": "Некорректный номер или название"},
}


def save_club(session):
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, 'Клуб с таким названием уже существует или содержит мероприятия') from exc


@router.post('/clubs', response_model=Club, status_code=201, summary='Создать клуб',
             responses={k: v for k, v in CLUB_ERRORS.items() if k != 404})
def create_club(payload: ClubCreate, session: SessionDep):
    """Создаёт клуб с уникальным без учёта регистра названием, пробелы по краям удаляются."""
    club = ClubModel(name=payload.name, slug=f'club-{uuid4().hex}')
    session.add(club)
    save_club(session)
    return club


@router.patch('/clubs/{club_id}', response_model=Club, summary='Переименовать клуб', responses=CLUB_ERRORS)
def update_club(club_id: int, payload: ClubCreate, session: SessionDep):
    """Меняет название клуба, сохраняя его номер и slug."""
    club = get_club(club_id, session)
    club.name = payload.name
    save_club(session)
    return club


@router.delete('/clubs/{club_id}', status_code=204, summary='Удалить клуб', responses=CLUB_ERRORS)
def delete_club(club_id: int, session: SessionDep):
    """Удаляет только клуб без мероприятий; при конфликте сообщает их количество."""
    club = session.scalar(select(ClubModel).where(ClubModel.id == club_id).with_for_update())
    if club is None:
        raise HTTPException(404, 'Клуб не найден')
    count = session.scalar(select(func.count()).select_from(Event).where(Event.club_id == club_id))
    if count:
        raise HTTPException(409, f'Нельзя удалить клуб: мероприятий — {count}')
    session.delete(club)
    save_club(session)


@router.get("/clubs", response_model=list[Club], summary="Клубы")
def list_clubs(session: SessionDep):
    return session.scalars(select(ClubModel).order_by(ClubModel.name)).all()


@router.get('/clubs/slug/{slug}', response_model=Club, summary='Клуб по slug',
            responses={404: {'model': ErrorResponse, 'description': 'Клуб не найден'}})
def club_by_slug(slug: str, session: SessionDep):
    """Публичные название, описание и номер клуба для страницы клуба."""
    club = session.scalar(select(ClubModel).where(ClubModel.slug == slug))
    if club is None:
        raise HTTPException(404, 'Клуб не найден')
    return club


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses={404: {"model": ErrorResponse, "description": "Клуб не найден"}},
    summary="Один клуб",
)
def get_club(club_id: int, session: SessionDep):
    club = session.get(ClubModel, club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


@router.get("/rooms", response_model=list[Room], summary="Аудитории")
def list_rooms(session: SessionDep):
    return session.scalars(select(RoomModel).order_by(RoomModel.name)).all()
