from collections.abc import AsyncIterable

import psycopg
from fastapi import APIRouter, HTTPException, status
from fastapi.sse import EventSourceResponse, ServerSentEvent
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select

from app.db import SessionLocal
from app.live import hub, seats_snapshot, viewers_hub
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
            yield ServerSentEvent(event="seats", raw_data=payload)
    finally:
        hub.unsubscribe(subscription)


def public_event_exists(event_id: int) -> bool:
    with SessionLocal() as session:
        return session.scalar(
            select(Event.id).where(Event.id == event_id, Event.status == "published")
        ) is not None


@router.get(
    "/events/{event_id}/viewers",
    response_class=EventSourceResponse,
    summary="РЎРєРѕР»СЊРєРѕ Р·СЂРёС‚РµР»РµР№ СЃРµР№С‡Р°СЃ",
)
async def viewers_stream(event_id: int) -> AsyncIterable[ServerSentEvent]:
    exists = await run_in_threadpool(public_event_exists, event_id)
    if not exists:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "РњРµСЂРѕРїСЂРёСЏС‚РёРµ РЅРµ РЅР°Р№РґРµРЅРѕ")

    subscription = viewers_hub.subscribe(event_id)
    try:
        yield ServerSentEvent(
            event="snapshot",
            data={"event_id": event_id, "viewers": viewers_hub.count(event_id)},
            retry=3000,
        )
        while not (subscription.dropped and subscription.queue.empty()):
            payload = await subscription.queue.get()
            yield ServerSentEvent(event="viewers", raw_data=payload)
    finally:
        viewers_hub.unsubscribe(subscription)
