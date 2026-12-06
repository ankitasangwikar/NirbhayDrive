import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.services.live_events import broker, format_sse

router = APIRouter(prefix="/live", tags=["Live Updates"])

HEARTBEAT_SECONDS = 15


async def event_stream(request: Request, heartbeat: float = HEARTBEAT_SECONDS):
    queue = broker.subscribe()
    try:
        yield format_sse({"type": "connected", "timestamp": None, "data": {"message": "subscribed"}})
        while not await request.is_disconnected():
            try:
                event = await asyncio.wait_for(queue.get(), timeout=heartbeat)
                if event is None:
                    break
                yield format_sse(event)
            except asyncio.TimeoutError:
                yield ": heartbeat\n\n"
    finally:
        broker.unsubscribe(queue)


@router.get("/events", summary="Server-Sent Events stream of new detections, incidents, risk results and alerts")
async def live_events(request: Request):
    return StreamingResponse(
        event_stream(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )
