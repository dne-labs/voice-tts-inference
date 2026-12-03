from streaming_tts.config import settings
from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.engine.vllm_omni_backend import VLLMOmniBackend


def create_engine() -> TTSEngineBackend:
    """Create the configured vLLM-Omni backend."""
    if "qwen3-tts" not in settings.model_name.lower():
        raise ValueError(
            f"Expected a Qwen3-TTS model, got {settings.model_name!r}."
        )

    return VLLMOmniBackend()