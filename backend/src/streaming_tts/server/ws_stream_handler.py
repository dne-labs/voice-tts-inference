from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from streaming_tts.schemas import SynthesizeRequest
from streaming_tts.server.dependencies import get_tts_engine
from streaming_tts.server.session_manager import session_manager
from streaming_tts.telemetry.metrics import RequestMetrics

router = APIRouter()


@router.websocket("/ws/synthesize")
async def synthesize_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    engine = get_tts_engine()
    request_id: str | None = None
    metrics = RequestMetrics()

    try:
        payload = await websocket.receive_json()
        request = SynthesizeRequest.model_validate(payload)
        request_id = websocket.query_params.get("request_id", "default")
        session = session_manager.create(request_id)

        async for audio_chunk in engine.stream_audio(request):
            if session.cancel_event.is_set():
                break

            metrics.record_chunk()
            await websocket.send_bytes(audio_chunk)

        metrics.complete()
        await websocket.send_json(
            {
                "request_id": request_id,
                "status": "complete",
                "ttfa_ms": metrics.ttfa_ms,
                "total_duration_ms": metrics.total_duration_ms,
                "chunks_sent": metrics.chunks_sent,
            }
        )

    except WebSocketDisconnect:
        if request_id is not None:
            session_manager.cancel(request_id)
    except Exception as exc:
        await websocket.send_json({"error": str(exc)})
    finally:
        if request_id is not None:
            session_manager.remove(request_id)
        await websocket.close()