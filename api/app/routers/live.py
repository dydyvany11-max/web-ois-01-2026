import asyncio
from collections.abc import AsyncIterable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent
from starlette.concurrency import run_in_threadpool

from app.auth import OptionalUser, can_manage
from app.db import SessionDep, SessionLocal
from app.live import hub, seats_snapshot, viewers
from app.models import Event

router = APIRouter(prefix="/api/live", tags=["Реальное время"])

def load_snapshot() -> list[dict]:
    with SessionLocal() as session:
        return seats_snapshot(session)

@router.get("/seats", response_class=EventSourceResponse, summary="Поток свободных мест")
async def seats_stream() -> AsyncIterable[ServerSentEvent]:
    subscription = hub.subscribe()
    try:
        snapshot = await run_in_threadpool(load_snapshot)
        yield ServerSentEvent(event="snapshot", data=snapshot, retry=3000)
        while not (subscription.dropped and subscription.queue.empty()):
            payload = await subscription.queue.get()
            if payload is None:
                break
            yield ServerSentEvent(event="seats", raw_data=payload)
    finally:
        hub.unsubscribe(subscription)


def check_viewer_access(event_id: int, user: OptionalUser, session: SessionDep) -> None:
    event = session.get(Event, event_id)
    if event is None or (event.status != "published" and not can_manage(user, event.club)):
        raise HTTPException(404, "Мероприятие не найдено")
    session.close()

@router.get(
    "/events/{event_id}/viewers",
    response_class=EventSourceResponse,
    dependencies=[Depends(check_viewer_access)],
    summary="Зрители мероприятия",
)
async def event_viewers(event_id: int) -> AsyncIterable[ServerSentEvent]:
    queue = viewers.subscribe(event_id)
    try:
        while True:
            try:
                count = await asyncio.wait_for(queue.get(), timeout=5)
            except TimeoutError:
                yield ServerSentEvent(comment="keep-alive")
            else:
                yield ServerSentEvent(event="viewers", data=count)
    finally:
        viewers.unsubscribe(event_id, queue)
