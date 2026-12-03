from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.engine.vllm_omni_backend import VLLMOmniBackend
from streaming_tts.voice_cloning.voice_store import VoiceStore


def create_engine(voice_store: VoiceStore) -> TTSEngineBackend:
    """Create the gateway adapter for the configured vLLM-Omni server."""
    return VLLMOmniBackend(voice_store=voice_store)
