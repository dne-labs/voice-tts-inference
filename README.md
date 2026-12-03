# Streaming TTS inference

A small end-to-end text-to-speech lab built around a FastAPI gateway and a separate vLLM-Omni model server.

- The gateway accepts synthesis requests over WebSocket and relays raw PCM16 audio chunks.
- The Next.js frontend plays arriving chunks, shows TTFA, and runs a small concurrency sweep.
- Voice enrollment stores reference clips and uses them with a Qwen3-TTS Base checkpoint.
- A Python benchmark script measures client-observed TTFA and generation time.

The model server must run on a supported GPU host. The gateway and frontend can run on a separate machine.

- [Backend, GPU setup, voice cloning, and benchmark instructions](backend/README.md)
- Start the frontend from frontend with npm install and npm run dev.
- Set frontend/.env.local from frontend/.env.local.example if the backend is not at 127.0.0.1:8000.

This is an inference prototype. It does not include user authentication, speaker-quality evaluation, or a published performance report. Restrict deployed services to a trusted network and only enroll voices you have permission to use.
