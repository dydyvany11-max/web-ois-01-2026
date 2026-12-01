import asyncio
import logging
from dataclasses import dataclass, field
from threading import Event as ThreadEvent

import psycopg
from sqlalchemy import select, func, make_url
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import FREE_SEATS, Event

CHANNEL = "seats"
logger= logging.getLogger("app.live")

LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)

def seats_snapshot(session: Session) -> list[dict]:
    return [
        {"event_id": event_id, "free_seats": free, "status": "published", "capacity": capacity}
        for event_id, free, capacity in session.execute(
            select(Event.id, FREE_SEATS, Event.capacity)
            .where(Event.status == "published", Event.starts_at > func.now())
        )
    ]

@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str | None] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


class SeatsHub:

    def __init__(self) -> None:
        self._subscriptions: set[Subscription] = set()

    @property
    def size(self) -> int:
        return len(self._subscriptions)

    def subscribe(self) -> Subscription:
        subscription = Subscription()
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    def publish(self, payload: str) -> None:
        for subscription in list(self._subscriptions):
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions.discard(subscription)

    def reconnect_clients(self) -> None:
        for subscription in self._subscriptions:
            while not subscription.queue.empty():
                subscription.queue.get_nowait()
            subscription.queue.put_nowait(None)
        self._subscriptions.clear()

    async def listen(self) -> None:
        """Одно выделенное соединение LISTEN на процесс API."""
        loop = asyncio.get_running_loop()
        stop = ThreadEvent()
        listener = loop.run_in_executor(None, self._listen, loop, stop)
        try:
            await asyncio.shield(listener)
        finally:
            stop.set()
            await listener

    def _listen(self, loop: asyncio.AbstractEventLoop, stop: ThreadEvent) -> None:
        while not stop.is_set():
            try:
                with psycopg.connect(LISTEN_DSN, autocommit=True, connect_timeout=3) as conn:
                    conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: слушаю канал %s", CHANNEL)
                    while not stop.is_set():
                        for notify in conn.notifies(timeout=1):
                            loop.call_soon_threadsafe(self.publish, notify.payload)
            except psycopg.OperationalError as exc:
                loop.call_soon_threadsafe(self.reconnect_clients)
                logger.warning("live: нет соединения с базой (%s), повтор через 2 с", exc)
                stop.wait(2)

hub = SeatsHub()


class ViewersHub:
    """Активные SSE-соединения по мероприятиям в текущем процессе."""

    def __init__(self) -> None:
        self._events: dict[int, set[asyncio.Queue[int]]] = {}

    @staticmethod
    def _broadcast(queues: set[asyncio.Queue[int]]) -> None:
        for queue in queues:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(len(queues))

    def subscribe(self, event_id: int) -> asyncio.Queue[int]:
        queue: asyncio.Queue[int] = asyncio.Queue(maxsize=1)
        queues = self._events.setdefault(event_id, set())
        queues.add(queue)
        self._broadcast(queues)
        return queue

    def unsubscribe(self, event_id: int, queue: asyncio.Queue[int]) -> None:
        queues = self._events[event_id]
        queues.remove(queue)
        if queues:
            self._broadcast(queues)
        else:
            del self._events[event_id]


viewers = ViewersHub()
