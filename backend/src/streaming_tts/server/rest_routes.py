from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status

from streaming_tts.config import settings
from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.schemas import (
    HealthResponse,
    VoiceEnrollmentResponse,
    VoiceSummary,
)
from streaming_tts.server.dependencies import get_tts_engine, get_voice_store
from streaming_tts.voice_cloning.voice_store import VoiceStore

router = APIRouter()
_ALLOWED_AUDIO_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp4",
    "audio/webm",
    "audio/ogg",
    "audio/flac",
}


@router.get("/health", response_model=HealthResponse)
async def health_check(
    engine: TTSEngineBackend = Depends(get_tts_engine),
) -> HealthResponse:
    model_ready = await engine.is_ready()
    return HealthResponse(
        status="ok" if model_ready else "degraded",
        model_ready=model_ready,
    )


@router.get("/ready", response_model=HealthResponse)
async def readiness_check(
    engine: TTSEngineBackend = Depends(get_tts_engine),
) -> HealthResponse:
    model_ready = await engine.is_ready()
    result = HealthResponse(
        status="ready" if model_ready else "not_ready",
        model_ready=model_ready,
    )
    if not model_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.model_dump(),
        )
    return result


@router.post(
    "/voices/enroll",
    response_model=VoiceEnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def enroll_voice(
    audio: UploadFile = File(...),
    reference_text: str | None = Form(default=None, max_length=5000),
    consent_confirmed: bool = Form(default=False),
    store: VoiceStore = Depends(get_voice_store),
) -> VoiceEnrollmentResponse:
    if not consent_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirm that you have permission to clone this voice.",
        )

    content_type = (audio.content_type or "").split(";", maxsplit=1)[0].lower()
    if content_type not in _ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Upload WAV, MP3, MP4, WebM, OGG, or FLAC audio.",
        )

    content = await audio.read(settings.max_audio_upload_bytes + 1)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio file is empty.",
        )
    if len(content) > settings.max_audio_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Audio exceeds the {settings.max_audio_upload_mb} MB upload limit.",
        )

    voice = await store.create(
        audio=content,
        content_type=content_type,
        reference_text=reference_text.strip() if reference_text and reference_text.strip() else None,
    )
    return VoiceEnrollmentResponse(
        voice_id=voice.voice_id,
        status="created",
        created_at=voice.created_at,
    )


@router.get("/voices", response_model=list[VoiceSummary])
async def list_voices(
    store: VoiceStore = Depends(get_voice_store),
) -> list[VoiceSummary]:
    return [
        VoiceSummary(
            voice_id=voice.voice_id,
            reference_text=voice.reference_text,
            created_at=voice.created_at,
        )
        for voice in await store.list()
    ]


@router.delete("/voices/{voice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_voice(
    voice_id: str,
    store: VoiceStore = Depends(get_voice_store),
) -> Response:
    if not await store.delete(voice_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
