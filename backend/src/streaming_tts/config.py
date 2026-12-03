import os


class Settings:
    app_name: str = "Streaming TTS API"
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))

    model_name: str = os.getenv(
        "TTS_MODEL",
        "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
    )
    device: str = os.getenv("TTS_DEVICE", "cuda")
    sample_rate: int = int(os.getenv("TTS_SAMPLE_RATE", "24000"))
    vllm_omni_base_url: str = os.getenv(
        "VLLM_OMNI_BASE_URL",
        "http://localhost:8091",
    )


settings = Settings()