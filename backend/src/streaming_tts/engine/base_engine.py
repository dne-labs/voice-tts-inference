from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from streaming_tts.schemas import SynthesizeRequest


class TTSEngineBackend(ABC):
    @abstractmethod
    async def stream_audio(self, request: SynthesizeRequest) -> AsyncIterator[bytes]:
        """Generate speech and yield audio chunks as PCM bytes."""
        raise NotImplementedError

    @abstractmethod
    async def is_ready(self) -> bool:
        """Return weather the model is loaded and ready to server requests."""
        raise NotImplemented