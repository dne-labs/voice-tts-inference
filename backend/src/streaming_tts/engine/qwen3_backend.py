from collections.abc import AsyncIterator

from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.schemas import SynthesizeRequest

class Qwen3TTSBackend(TTSEngineBackend):
    async def stream_audio(self, request: SynthesizeRequest) -> AsyncIterator[bytes]:
        raise NotImplementedError( "Qwen3-TTS audio streaming has not been implemented yet.")
        yield b""

    async def is_ready(self) -> bool:
        return False