from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Streaming TTS API"
    host: str = "127.0.0.1"
    port: int = 8000

    model_name: str = "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice"
    sample_rate: int = 24_000
    vllm_omni_base_url: str = "http://127.0.0.1:8091"
    vllm_api_key: str | None = None
    vllm_request_timeout_seconds: float = 600.0

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    voice_storage_dir: Path = Path("./data/voices")
    max_audio_upload_mb: int = 10

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_audio_upload_bytes(self) -> int:
        return self.max_audio_upload_mb * 1024 * 1024


settings = Settings()
