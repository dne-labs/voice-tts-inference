from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from streaming_tts.schemas import SynthesizeRequest


class TTSEngineBackend(ABC):
    @abstractmethod
    async def stream_audio(self, request: SynthesizeRequest) -> AsyncIterator[bytes]:
        """Generate speech and yield raw PCM16 audio chunks."""
        raise NotImplementedError

    @abstractmethod
    async def is_ready(self) -> bool:
        """Return whether the configured model server is ready."""
        raise NotImplementedError

    @abstractmethod
    async def aclose(self) -> None:
        """Release network clients or other engine resources."""
        raise NotImplementedError
