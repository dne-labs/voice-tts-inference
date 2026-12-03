import asyncio
import logging
from uuid import uuid4

import httpx
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from starlette.websockets import WebSocketState

from streaming_tts.config import settings
from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.schemas import SynthesizeRequest
from streaming_tts.server.session_manager import session_manager
from streaming_tts.telemetry.metrics import RequestMetrics

logger = logging.getLogger(__name__)
router = APIRouter()


async def _send_error(websocket: WebSocket, code: str, message: str) -> None:
    try:
        await websocket.send_json(
            {"type": "error", "error": {"code": code, "message": message}}
        )
    except (WebSocketDisconnect, RuntimeError):
        pass


@router.websocket("/ws/synthesize")
async def synthesize_stream(websocket: WebSocket) -> None:
    origin = websocket.headers.get("origin")
    if origin and origin not in settings.allowed_origins:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    request_id: str | None = None
    session = None
    stream_task: asyncio.Task[None] | None = None
    engine: TTSEngineBackend = websocket.app.state.tts_engine

    try:
        payload = await websocket.receive_json()
        request = SynthesizeRequest.model_validate(payload)
        request_id = request.request_id or uuid4().hex
        session = session_manager.create(request_id)
        metrics = RequestMetrics()

        async def stream_to_client() -> None:
            async for chunk in engine.stream_audio(request):
                if session.cancel_event.is_set():
                    break
                if not chunk:
                    continue
                metrics.record_chunk()
                await websocket.send_bytes(chunk)

            metrics.complete()
            await websocket.send_json(
                {
                    "type": "done",
                    "request_id": request_id,
                    "status": "cancelled" if session.cancel_event.is_set() else "complete",
                    "sample_rate": settings.sample_rate,
                    "audio_format": "pcm_s16le",
                    "ttfa_ms": metrics.ttfa_ms,
                    "total_duration_ms": metrics.total_duration_ms,
                    "chunks_sent": metrics.chunks_sent,
                }
            )

        stream_task = asyncio.create_task(stream_to_client())

        while not stream_task.done():
            receive_task = asyncio.create_task(websocket.receive_json())
            done, _ = await asyncio.wait(
                {stream_task, receive_task},
                return_when=asyncio.FIRST_COMPLETED,
            )

            if stream_task in done:
                receive_task.cancel()
                await asyncio.gather(receive_task, return_exceptions=True)
                break

            control = receive_task.result()
            if not isinstance(control, dict) or control.get("type") != "cancel":
                await _send_error(
                    websocket,
                    "invalid_control_message",
                    "Only a cancel control message is accepted after synthesis starts.",
                )
                session_manager.cancel(request_id)
                stream_task.cancel()
                await asyncio.gather(stream_task, return_exceptions=True)
                break

            supplied_id = control.get("request_id")
            if supplied_id is not None and supplied_id != request_id:
                await _send_error(
                    websocket,
                    "request_id_mismatch",
                    "The cancel request_id does not match this synthesis session.",
                )
                continue

            session_manager.cancel(request_id)
            stream_task.cancel()
            await asyncio.gather(stream_task, return_exceptions=True)
            metrics.complete()
            await websocket.send_json(
                {
                    "type": "done",
                    "request_id": request_id,
                    "status": "cancelled",
                    "sample_rate": settings.sample_rate,
                    "audio_format": "pcm_s16le",
                    "ttfa_ms": metrics.ttfa_ms,
                    "total_duration_ms": metrics.total_duration_ms,
                    "chunks_sent": metrics.chunks_sent,
                }
            )
            break

        if stream_task.cancelled():
            return
        await stream_task

    except WebSocketDisconnect:
        if request_id is not None:
            session_manager.cancel(request_id)
    except ValidationError:
        await _send_error(
            websocket,
            "invalid_request",
            "Send valid text, voice_id, and language fields.",
        )
    except httpx.HTTPStatusError as exc:
        logger.warning("vLLM-Omni rejected synthesis with HTTP %s", exc.response.status_code)
        await _send_error(
            websocket,
            "upstream_rejected",
            f"The vLLM-Omni server returned HTTP {exc.response.status_code}.",
        )
    except httpx.HTTPError:
        logger.exception("Could not connect to vLLM-Omni")
        await _send_error(
            websocket,
            "upstream_unavailable",
            "Could not reach the vLLM-Omni server.",
        )
    except ValueError as exc:
        await _send_error(websocket, "invalid_synthesis_request", str(exc))
    except Exception:
        logger.exception("Unexpected WebSocket synthesis error")
        await _send_error(websocket, "synthesis_failed", "Speech generation failed.")
    finally:
        if stream_task is not None and not stream_task.done():
            stream_task.cancel()
            await asyncio.gather(stream_task, return_exceptions=True)
        if request_id is not None:
            session_manager.remove(request_id)
        if websocket.application_state == WebSocketState.CONNECTED:
            try:
                await websocket.close()
            except RuntimeError:
                pass
