from pydantic import BaseModel, Field

class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    voice_id: str | None = None
    language: str = "en"

class SynthesizeResponse(BaseModel):
    request_id: str
    status: str
    sample_rate: int
    audio_format: str = "pcm_s16le"

class VoiceEnrollmentResponse(BaseModel):
    voice_id: str
    status: str

class HealthResponse(BaseModel):
    status: str
    model_ready : bool