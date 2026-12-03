from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from streaming_tts.config import settings
from streaming_tts.engine.factory import create_engine
from streaming_tts.server.rest_routes import router as rest_router
from streaming_tts.server.ws_stream_handler import router as ws_router
from streaming_tts.voice_cloning.voice_store import VoiceStore


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    voice_store = VoiceStore(settings.voice_storage_dir)
    engine = create_engine(voice_store)
    app.state.voice_store = voice_store
    app.state.tts_engine = engine
    try:
        yield
    finally:
        await engine.aclose()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)
app.include_router(rest_router)
app.include_router(ws_router)
