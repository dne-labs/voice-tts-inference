# Streaming TTS backend

This FastAPI service is a gateway. It does not load model weights or require a GPU. It forwards synthesis requests to a separate vLLM-Omni server, which must run on a supported GPU machine.

## 1. Start Qwen3-TTS with vLLM-Omni on the GPU machine

Use a Linux GPU host with a supported NVIDIA/CUDA setup, Python 3.12, and enough disk space for PyTorch, CUDA dependencies, and the model. Follow the matching installation guide if your GPU platform differs.

    uv venv --python 3.12 --seed
    source .venv/bin/activate

    uv pip install vllm==0.34.0 --torch-backend=cu130
    uv pip install vllm-omni==0.34.0
    uv pip check

Start the CustomVoice checkpoint:

    vllm serve Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice \
      --deploy-config vllm_omni/deploy/qwen3_tts.yaml \
      --omni \
      --host 0.0.0.0 \
      --port 8091 \
      --trust-remote-code

Keep the model server running. Check it from a terminal that can reach the GPU host:

    curl http://GPU_HOST:8091/health

If the model server and gateway are on the same machine, use http://127.0.0.1:8091. For separate machines, set the gateway URL to the GPU host's private network address and permit port 8091 only from trusted clients.

## 2. Start the FastAPI gateway

In another terminal, from this directory:

    uv sync
    cp .env.example .env

Edit .env so VLLM_OMNI_BASE_URL points to the GPU server and TTS_MODEL exactly matches the model loaded by vLLM-Omni. Then run:

    uv run uvicorn streaming_tts.server.app:app --app-dir src --host 0.0.0.0 --port 8000

Check gateway health and model readiness:

    curl http://127.0.0.1:8000/health
    curl http://127.0.0.1:8000/ready

The gateway listens on 127.0.0.1:8000 by default. Set HOST=0.0.0.0 in .env only if other machines or a browser on another device must reach it. Keep both servers behind a trusted network or reverse proxy; this starter gateway does not provide user authentication.

## 3. Start the browser frontend

The frontend is a separate Next.js app. In another terminal, from the repository root:

    cd frontend
    cp .env.local.example .env.local
    npm install
    npm run dev

Open http://localhost:3000. Set NEXT_PUBLIC_TTS_API_URL and NEXT_PUBLIC_TTS_WS_URL in frontend/.env.local when the gateway uses another address. Add the frontend's exact origin to CORS_ORIGINS in backend/.env.

## WebSocket protocol

The browser connects to ws://127.0.0.1:8000/ws/synthesize and sends one JSON request:

    {
      "text": "Hello, this is a streaming speech test.",
      "voice_id": "vivian",
      "language": "English",
      "request_id": "demo-1"
    }

The server replies with binary frames containing raw PCM16 little-endian mono audio at TTS_SAMPLE_RATE, followed by a JSON message:

    {
      "type": "done",
      "request_id": "demo-1",
      "status": "complete",
      "sample_rate": 24000,
      "audio_format": "pcm_s16le",
      "ttfa_ms": 123.4,
      "total_duration_ms": 850.2,
      "chunks_sent": 8
    }

While generation is running, send {"type":"cancel","request_id":"demo-1"} to cancel it. /health reports gateway health and model readiness; /ready returns HTTP 503 until the vLLM-Omni server responds successfully.

## Voice cloning

The default CustomVoice checkpoint supports built-in speakers such as vivian and ryan; it does not clone uploaded voices. For cloning, start a matching Qwen3-TTS Base checkpoint on vLLM-Omni and set TTS_MODEL to that exact Base model on the gateway and model server. The gateway stores reference clips in VOICE_STORAGE_DIR and sends them to vLLM-Omni as data URLs during synthesis.

Enroll a clip (the API accepts WAV, MP3, MP4, WebM, OGG, or FLAC up to MAX_AUDIO_UPLOAD_MB):

    curl -X POST http://127.0.0.1:8000/voices/enroll \
      -F 'audio=@reference.wav' \
      -F 'reference_text=The words spoken in the reference clip' \
      -F 'consent_confirmed=true'

Use the returned voice_id in a synthesis request. reference_text should match the uploaded clip. If omitted, the gateway requests x-vector-only conditioning. List voices at GET /voices and delete a stored clip at DELETE /voices/{voice_id}. Enrollment requires explicit confirmation that you have permission to clone the voice. Store uploaded reference audio securely and remove it when it is no longer needed.

## Benchmarks

From the repository root, while both servers are running:

    uv run --project backend python benchmarks/bench_concurrency.py \
      --url ws://127.0.0.1:8000/ws/synthesize \
      --concurrency 1 2 4 8 \
      --requests-per-level 8

This reports client-observed TTFA percentiles, end-to-end time, PCM bytes, and generated-audio-seconds per wall-second. It is a starter benchmark, not a quality evaluation; run repeated warmed and cold trials separately before claiming performance improvements.
