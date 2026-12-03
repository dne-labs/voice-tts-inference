from fastapi import APIRouter, Depends

from streaming_tts.schemas import HealthResponse
from streaming_tts.engine import TTSEngineBackend
from streaming_tts.server.dependencies import get_tts_engine


router = APIRouter()

@router.get("/health", response_model=HealthResponse)
async def health_check(engine: TTSEngineBackend = Depends(get_tts_engine),
) -> HealthResponse:
    return HealthResponse(status="ok", model_ready=await engine.is_ready(),
    )


