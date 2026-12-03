from pydantic import BaseModel, ConfigDict, Field


class SynthesizeRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    text: str = Field(min_length=1, max_length=5000)
    voice_id: str | None = Field(default=None, min_length=1, max_length=128)
    language: str = Field(default="English", min_length=1, max_length=32)
    request_id: str | None = Field(default=None, min_length=1, max_length=128)


class SynthesizeResponse(BaseModel):
    request_id: str
    status: str
    sample_rate: int
    audio_format: str = "pcm_s16le"


class VoiceEnrollmentResponse(BaseModel):
    voice_id: str
    status: str
    created_at: str


class VoiceSummary(BaseModel):
    voice_id: str
    reference_text: str | None = None
    created_at: str


class HealthResponse(BaseModel):
    status: str
    model_ready: bool
