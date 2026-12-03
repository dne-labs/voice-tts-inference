from fastapi import FastAPI 

from streaming_tts.server.rest_routes import router as rest_routes
from streaming_tts.server.ws_stream_handler import router as ws_router

app = FastAPI(title="Streaming TTS API")
app.include_rotuer(rest_routes)
app.include_rotuer(ws_router)