from fastapi import APIRouter
from sqlalchemy import select

from app.auth import CurrentUser
from app.db import SessionDep
from app.models import Event, Registration, Room
from app.schemas import MyRegistration

router = APIRouter(prefix="/api/me", tags=["Личный кабинет"])


@router.get("/registrations", response_model=list[MyRegistration], summary="Мои активные записи")
def list_my_registrations(user: CurrentUser, session: SessionDep):
    return session.execute(
        select(Event.id.label("event_id"), Event.title, Event.starts_at, Room.name.label("room"))
        .join(Registration, Registration.event_id == Event.id)
        .join(Room, Event.room_id == Room.id)
        .where(Registration.user_id == user.id, Registration.status == "active")
        .order_by(Event.starts_at, Event.id)
    ).mappings().all()
