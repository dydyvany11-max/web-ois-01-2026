from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select, update

from app.db import SessionDep
from app.models import Event, Registration, User

router = APIRouter(prefix="/api/events/{event_id}/registrations", tags=["Записи"])


def lock_event(session: SessionDep, event_id: int) -> Event:
    event = session.get(Event, event_id, with_for_update=True)
    if event is None:
        raise HTTPException(404, "Мероприятие не найдено")
    return event


@router.post("/{user_id}", status_code=201, summary="Записаться на мероприятие")
def register(event_id: int, user_id: int, session: SessionDep):
    event = lock_event(session, event_id)
    if session.get(User, user_id) is None:
        raise HTTPException(404, "Пользователь не найден")
    if event.status != "published" or event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Запись закрыта")
    existing = session.scalar(select(Registration.id).where(
        Registration.event_id == event_id, Registration.user_id == user_id,
        Registration.status == "active",
    ))
    if existing is not None:
        raise HTTPException(409, "Пользователь уже записан")
    # После получения блокировки этот запрос видит записи предыдущей транзакции.
    if session.scalar(select(Event.free_seats).where(Event.id == event_id)) <= 0:
        raise HTTPException(409, "Свободных мест нет")
    registration = Registration(event_id=event_id, user_id=user_id)
    session.add(registration)
    session.flush()
    result = {"id": registration.id, "status": registration.status}
    session.commit()
    return result


@router.delete("/{user_id}", status_code=204, summary="Отменить запись")
def cancel(event_id: int, user_id: int, session: SessionDep):
    event = lock_event(session, event_id)
    active = session.scalar(select(Registration.id).where(
        Registration.event_id == event_id, Registration.user_id == user_id,
        Registration.status == "active",
    ))
    if active is None:
        raise HTTPException(404, "Активная запись не найдена")
    if event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Мероприятие уже началось")
    session.execute(update(Registration).where(Registration.id == active).values(status="cancelled"))
    session.commit()
    return Response(status_code=204)
