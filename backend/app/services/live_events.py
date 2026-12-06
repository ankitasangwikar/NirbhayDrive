"""In-process event broker for Server-Sent Events (single backend worker)."""
import asyncio
import json
from typing import Any

from app.models.common import utc_now


class EventBroker:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue] = set()

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)

    def subscribe(self, maxsize: int = 100) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)

    def publish(self, event_type: str, data: Any) -> dict:
        event = {"type": event_type, "timestamp": utc_now().isoformat(), "data": data}
        for queue in list(self._subscribers):
            if queue.full():  # slow client: drop its oldest event
                queue.get_nowait()
            queue.put_nowait(event)
        return event


def format_sse(event: dict) -> str:
    return f"event: {event['type']}\ndata: {json.dumps(event, default=str)}\n\n"


broker = EventBroker()
