from fastapi import APIRouter, HTTPException, status

from app import storage
from app.schemas import Club, ClubCreate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])

CLUB_ERRORS = {
    404: {"model": ErrorResponse, "description": "Клуб не найден"},
    409: {"model": ErrorResponse, "description": "Название занято или у клуба есть мероприятия"},
    422: {"model": ErrorResponse, "description": "Некорректный номер или название"},
}


def ensure_unique_name(name: str, exclude_id: int | None = None):
    if any(c['id'] != exclude_id and c['name'].casefold() == name.casefold()
           for c in storage.CLUBS.values()):
        raise HTTPException(409, "Клуб с таким названием уже существует")


@router.post('/clubs', response_model=Club, status_code=201,
             summary='Создать клуб', responses={k: v for k, v in CLUB_ERRORS.items() if k != 404})
def create_club(payload: ClubCreate):
    """Создаёт клуб. Название обрезается по краям и уникально без учёта регистра."""
    ensure_unique_name(payload.name)
    club = {'id': storage.next_club_id(), 'name': payload.name}
    storage.CLUBS[club['id']] = club
    return club


@router.patch('/clubs/{club_id}', response_model=Club, summary='Переименовать клуб', responses=CLUB_ERRORS)
def update_club(club_id: int, payload: ClubCreate):
    """Переименовывает существующий клуб; собственное имя разрешено оставить."""
    club = get_club(club_id)
    ensure_unique_name(payload.name, club_id)
    club['name'] = payload.name
    return club


@router.delete('/clubs/{club_id}', status_code=204, summary='Удалить клуб', responses=CLUB_ERRORS)
def delete_club(club_id: int):
    """Удаляет клуб без мероприятий; при конфликте сообщает их количество."""
    get_club(club_id)
    count = sum(e['club_id'] == club_id for e in storage.EVENTS.values())
    if count:
        raise HTTPException(409, f'Нельзя удалить клуб: мероприятий — {count}')
    del storage.CLUBS[club_id]


@router.get("/clubs", response_model=list[Club], summary="Клубы")
def list_clubs():
    return list(storage.CLUBS.values())


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses={404: {"model": ErrorResponse, "description": "Клуб не найден"}},
    summary="Один клуб",
)
def get_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


@router.get("/rooms", response_model=list[Room], summary="Аудитории")
def list_rooms():
    return list(storage.ROOMS.values())
