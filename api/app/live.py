import asyncio
import json
import logging
from collections import defaultdict
from dataclasses import dataclass, field

import psycopg
from sqlalchemy import select, func, make_url
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import FREE_SEATS, Event

CHANNEL = "seats"
logger= logging.getLogger("app.live")

LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)

def seats_snapshot(session: Session) -> list[dict]:
    rows = session.execute(
        select(Event.id, FREE_SEATS, Event.status).where(
            Event.status == "published", Event.starts_at > func.now()
        )
    ).all()
    return [
        {"event_id": event_id, "free_seats": free, "status": status}
        for event_id, free, status in rows
    ]

@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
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

    async def listen(self) -> None:
        """Одно соединение LISTEN на весь процесс. Оборвалось — через 2 секунды заново."""
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(LISTEN_DSN, autocommit=True) as conn:
                    await conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: слушаю канал %s", CHANNEL)
                    async for notify in conn.notifies():
                        self.publish(notify.payload)
            except psycopg.OperationalError as exc:
                logger.warning("live: нет соединения с базой (%s), повтор через 2 с", exc)
                await asyncio.sleep(2)

hub = SeatsHub()


@dataclass(eq=False)
class ViewerSubscription:
    event_id: int
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


class ViewersHub:
    """Viewer counts are intentionally process-local for this exercise."""

    def __init__(self) -> None:
        self._subscriptions: dict[int, set[ViewerSubscription]] = defaultdict(set)

    def count(self, event_id: int) -> int:
        return len(self._subscriptions.get(event_id, ()))

    def subscribe(self, event_id: int) -> ViewerSubscription:
        subscription = ViewerSubscription(event_id)
        self._subscriptions[event_id].add(subscription)
        self.publish(event_id, exclude=subscription)
        return subscription

    def unsubscribe(self, subscription: ViewerSubscription) -> None:
        subscriptions = self._subscriptions.get(subscription.event_id)
        if subscriptions is None or subscription not in subscriptions:
            return
        subscriptions.remove(subscription)
        if not subscriptions:
            self._subscriptions.pop(subscription.event_id, None)
        self.publish(subscription.event_id)

    def publish(self, event_id: int, exclude: ViewerSubscription | None = None) -> None:
        payload = json.dumps({"event_id": event_id, "viewers": self.count(event_id)})
        for subscription in list(self._subscriptions.get(event_id, ())):
            if subscription is exclude:
                continue
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions[event_id].discard(subscription)


viewers_hub = ViewersHub()
