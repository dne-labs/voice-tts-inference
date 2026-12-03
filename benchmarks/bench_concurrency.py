from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import time
from pathlib import Path
from typing import Any

import websockets


async def run_request(
    url: str,
    text: str,
    language: str,
    voice_id: str | None,
    sample_rate: int,
) -> dict[str, Any]:
    request_id = f"bench-{time.time_ns()}"
    payload: dict[str, Any] = {
        "text": text,
        "language": language,
        "request_id": request_id,
    }
    if voice_id:
        payload["voice_id"] = voice_id

    async with websockets.connect(url, max_size=None, open_timeout=20) as websocket:
        started_at = time.perf_counter()
        await websocket.send(json.dumps(payload))
        first_audio_at: float | None = None
        audio_bytes = 0

        while True:
            message = await websocket.recv()
            now = time.perf_counter()
            if isinstance(message, bytes):
                if first_audio_at is None:
                    first_audio_at = now
                audio_bytes += len(message)
                continue

            event = json.loads(message)
            if event.get("type") == "error":
                error = event.get("error", {})
                raise RuntimeError(error.get("message", "synthesis failed"))
            if event.get("type") == "done":
                if event.get("status") != "complete":
                    raise RuntimeError(f"request ended with status {event.get('status')}")
                break

        ended_at = time.perf_counter()
        if first_audio_at is None:
            raise RuntimeError("The request completed without an audio chunk.")

        elapsed_seconds = ended_at - started_at
        audio_seconds = audio_bytes / (2 * sample_rate)
        return {
            "ttfa_ms": (first_audio_at - started_at) * 1000,
            "elapsed_ms": elapsed_seconds * 1000,
            "audio_bytes": audio_bytes,
            "audio_seconds": audio_seconds,
            "audio_seconds_per_wall_second": (
                audio_seconds / elapsed_seconds if elapsed_seconds > 0 else 0.0
            ),
        }


def percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(quantile * len(ordered)) - 1)
    return ordered[index]


async def run_level(
    concurrency: int,
    request_count: int,
    url: str,
    text: str,
    language: str,
    voice_id: str | None,
    sample_rate: int,
) -> dict[str, Any]:
    semaphore = asyncio.Semaphore(concurrency)

    async def limited_request() -> dict[str, Any]:
        async with semaphore:
            return await run_request(url, text, language, voice_id, sample_rate)

    outcomes = await asyncio.gather(
        *(limited_request() for _ in range(request_count)),
        return_exceptions=True,
    )
    results = [item for item in outcomes if isinstance(item, dict)]
    errors = [str(item) for item in outcomes if isinstance(item, BaseException)]
    ttfa_values = [float(item["ttfa_ms"]) for item in results]
    elapsed_values = [float(item["elapsed_ms"]) for item in results]
    rate_values = [float(item["audio_seconds_per_wall_second"]) for item in results]

    return {
        "concurrency": concurrency,
        "requests": request_count,
        "succeeded": len(results),
        "failed": len(errors),
        "ttfa_p50_ms": statistics.median(ttfa_values) if ttfa_values else None,
        "ttfa_p90_ms": percentile(ttfa_values, 0.90) if ttfa_values else None,
        "ttfa_p99_ms": percentile(ttfa_values, 0.99) if ttfa_values else None,
        "elapsed_p50_ms": statistics.median(elapsed_values) if elapsed_values else None,
        "audio_seconds_per_wall_second": (
            statistics.mean(rate_values) if rate_values else None
        ),
        "errors": errors[:3],
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark WebSocket TTS concurrency.")
    parser.add_argument("--url", default="ws://127.0.0.1:8000/ws/synthesize")
    parser.add_argument("--concurrency", nargs="+", type=int, default=[1, 2, 4, 8])
    parser.add_argument("--requests-per-level", type=int, default=8)
    parser.add_argument("--text", default="This is a streaming text to speech benchmark.")
    parser.add_argument("--language", default="English")
    parser.add_argument("--voice-id")
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.requests_per_level < 1 or any(level < 1 for level in args.concurrency):
        parser.error("Concurrency levels and requests-per-level must be positive.")

    report = []
    for level in args.concurrency:
        result = await run_level(
            level,
            args.requests_per_level,
            args.url,
            args.text,
            args.language,
            args.voice_id,
            args.sample_rate,
        )
        report.append(result)
        print(
            f"concurrency={level:>3} success={result['succeeded']}/{result['requests']} "
            f"TTFA p50/p90/p99={result['ttfa_p50_ms']}/"
            f"{result['ttfa_p90_ms']}/{result['ttfa_p99_ms']} ms "
            f"audio/wall={result['audio_seconds_per_wall_second']}"
        )
        for error in result["errors"]:
            print(f"  error: {error}")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Saved benchmark report to {args.output}")


if __name__ == "__main__":
    asyncio.run(main())
