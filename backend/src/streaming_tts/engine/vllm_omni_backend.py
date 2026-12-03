from collections.abc import AsyncIterator
from base64 import b64encode

import httpx

from streaming_tts.config import settings
from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.schemas import SynthesizeRequest
from streaming_tts.voice_cloning.voice_store import VoiceStore


class VLLMOmniBackend(TTSEngineBackend):
    def __init__(self, voice_store: VoiceStore) -> None:
        self.base_url = settings.vllm_omni_base_url.rstrip("/")
        headers = {}
        if settings.vllm_api_key:
            headers["Authorization"] = f"Bearer {settings.vllm_api_key}"
        timeout = httpx.Timeout(
            settings.vllm_request_timeout_seconds,
            connect=10.0,
        )
        self._client = httpx.AsyncClient(timeout=timeout, headers=headers)
        self._voice_store = voice_store

    async def stream_audio(self, request: SynthesizeRequest) -> AsyncIterator[bytes]:
        payload: dict[str, object] = {
            "model": settings.model_name,
            "input": request.text,
            "language": request.language,
            "sample_rate": settings.sample_rate,
            "response_format": "pcm",
            "stream": True,
            "stream_format": "audio",
        }

        if request.voice_id:
            stored_voice = await self._voice_store.get(request.voice_id)
            if stored_voice is not None:
                if not settings.model_name.lower().endswith("-base"):
                    raise ValueError(
                        "Cloned voices require a Qwen3-TTS Base checkpoint. "
                        "Set TTS_MODEL to a -Base model on the vLLM-Omni server."
                    )
                payload["task_type"] = "Base"
                payload["ref_audio"] = (
                    f"data:{stored_voice.content_type};base64,"
                    f"{b64encode(stored_voice.audio).decode('ascii')}"
                )
                if stored_voice.reference_text:
                    payload["ref_text"] = stored_voice.reference_text
                else:
                    payload["x_vector_only_mode"] = True
            elif request.voice_id.startswith("clone_"):
                raise ValueError("The requested cloned voice was not found.")
            else:
                payload["voice"] = request.voice_id

        async with self._client.stream(
            "POST",
            f"{self.base_url}/v1/audio/speech",
            json=payload,
        ) as response:
            response.raise_for_status()
            received_audio = False
            async for chunk in response.aiter_bytes():
                if chunk:
                    received_audio = True
                    yield chunk

            if not received_audio:
                raise RuntimeError("The vLLM-Omni server returned an empty audio stream.")

    async def is_ready(self) -> bool:
        try:
            response = await self._client.get(f"{self.base_url}/health", timeout=5.0)
            return response.is_success
        except httpx.HTTPError:
            return False

    async def aclose(self) -> None:
        await self._client.aclose()
