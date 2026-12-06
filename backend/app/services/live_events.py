"""In-process event broker for Server-Sent Events (single backend worker)."""
import asyncio
import json
from typing import Any

from app.models.common import utc_now


class EventBroker:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue] = set()
        self._closed = False

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)

    def subscribe(self, maxsize: int = 100) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._subscribers.add(queue)
        if self._closed:
            queue.put_nowait(None)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)

    def close(self) -> None:
        """Wake every stream with a sentinel so open SSE connections end on shutdown."""
        self._closed = True
        for queue in list(self._subscribers):
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(None)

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


def _close_streams_on_server_exit() -> None:
    """uvicorn waits for open connections before running lifespan shutdown, so end SSE streams as soon as it is asked to exit."""
    try:
        from uvicorn.server import Server
    except ImportError:
        return
    if getattr(Server.handle_exit, "_closes_sse", False):
        return
    original = Server.handle_exit

    def handle_exit(self, sig, frame):
        broker.close()
        original(self, sig, frame)

    handle_exit._closes_sse = True
    Server.handle_exit = handle_exit


_close_streams_on_server_exit()
