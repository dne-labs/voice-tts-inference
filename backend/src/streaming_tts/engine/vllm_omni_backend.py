from collections.abc import AsyncIterator

import httpx

from streaming_tts.config import settings
from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.schemas import SynthesizeRequest


class VLLMOmniBackend(TTSEngineBackend):
    def __init__(self) -> None:
        self.base_url = settings.vllm_omni_base_url.rstrip("/")

    async def stream_audio(
        self, request: SynthesizeRequest
    ) -> AsyncIterator[bytes]:
        payload: dict[str, str | bool] = {
            "model": settings.model_name,
            "input": request.text,
            "language": request.language,
            "response_format": "pcm",
            "stream": True,
            "stream_format": "audio",
        }

        if request.voice_id:
            payload["voice"] = request.voice_id

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v1/audio/speech",
                json=payload,
            ) as response:
                response.raise_for_status()

                async for chunk in response.aiter_bytes():
                    if chunk:
                        yield chunk

    async def is_ready(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/health")
                return response.is_success
        except httpx.HTTPError:
            return False