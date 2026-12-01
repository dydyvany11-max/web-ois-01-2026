from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status

from app import storage
from app.schemas import Club, ClubCreate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])

ClubId = Annotated[int, Path(description="Идентификатор клуба.", examples=[1])]
CLUB_NOT_FOUND = {"model": ErrorResponse, "description": "Клуб не найден"}
NAME_CONFLICT = {"model": ErrorResponse, "description": "Название уже занято"}
INVALID_CLUB = {"model": ErrorResponse, "description": "Некорректное название или идентификатор клуба"}


def get_club_or_404(club_id: int) -> dict:
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


def check_club_name_available(name: str, club_id: int | None = None) -> None:
    normalized_name = name.casefold()
    for club in storage.CLUBS.values():
        if club["id"] != club_id and club["name"].casefold() == normalized_name:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Название «{name}» уже занято")


@router.get("/clubs", response_model=list[Club], summary="Клубы")
def list_clubs():
    with storage.lock:
        return list(storage.CLUBS.values())


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses={404: CLUB_NOT_FOUND},
    summary="Один клуб",
)
def get_club(club_id: int):
    with storage.lock:
        return get_club_or_404(club_id)


@router.post(
    "/clubs",
    response_model=Club,
    status_code=status.HTTP_201_CREATED,
    responses={409: NAME_CONFLICT, 422: INVALID_CLUB},
    summary="Создать клуб",
)
def create_club(payload: ClubCreate):
    """Создаёт клуб. Названия сравниваются без учёта регистра."""
    with storage.lock:
        check_club_name_available(payload.name)
        club = {"id": storage.next_club_id(), "name": payload.name}
        storage.CLUBS[club["id"]] = club
        return club


@router.patch(
    "/clubs/{club_id}",
    response_model=Club,
    responses={404: CLUB_NOT_FOUND, 409: NAME_CONFLICT, 422: INVALID_CLUB},
    summary="Переименовать клуб",
)
def update_club(club_id: ClubId, payload: ClubCreate):
    """Меняет название клуба с сохранением идентификатора и всех мероприятий."""
    with storage.lock:
        get_club_or_404(club_id)
        check_club_name_available(payload.name, club_id)
        club = {"id": club_id, "name": payload.name}
        storage.CLUBS[club_id] = club
        return club


@router.delete(
    "/clubs/{club_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        404: CLUB_NOT_FOUND,
        409: {"model": ErrorResponse, "description": "У клуба есть мероприятия"},
        422: INVALID_CLUB,
    },
    summary="Удалить клуб",
)
def delete_club(club_id: ClubId):
    """Удаляет клуб без мероприятий. При конфликте сообщает число мероприятий клуба."""
    with storage.lock:
        get_club_or_404(club_id)
        event_count = sum(event["club_id"] == club_id for event in storage.EVENTS.values())
        if event_count:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Клуб нельзя удалить. Количество мероприятий: {event_count}",
            )
        del storage.CLUBS[club_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/rooms", response_model=list[Room], summary="Аудитории")
def list_rooms():
    return list(storage.ROOMS.values())
