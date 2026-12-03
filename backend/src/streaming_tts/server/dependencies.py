from fastapi import Request

from streaming_tts.engine.base_engine import TTSEngineBackend
from streaming_tts.voice_cloning.voice_store import VoiceStore


def get_tts_engine(request: Request) -> TTSEngineBackend:
    return request.app.state.tts_engine


def get_voice_store(request: Request) -> VoiceStore:
    return request.app.state.voice_store
