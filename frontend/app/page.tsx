"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { ConcurrencyChart, type ConcurrencyPoint } from "@/components/ConcurrencyChart";
import { API_WS_URL, checkGateway, listVoices, type Voice } from "@/lib/api";
import { PcmStreamPlayer } from "@/lib/pcmPlayer";
import { measureSynthesis, openSynthesisSocket, type DoneEvent } from "@/lib/wsClient";

const BUILTIN_VOICES = ["vivian", "ryan", "aiden", "serena"];

export default function HomePage() {
  const [text, setText] = useState("Hello! This is a low-latency streaming text to speech demo.");
  const [language, setLanguage] = useState("English");
  const [voiceId, setVoiceId] = useState("vivian");
  const [voices, setVoices] = useState<Voice[]>([]);
  const [serviceReady, setServiceReady] = useState<boolean | null>(null);
  const [status, setStatus] = useState("Idle");
  const [error, setError] = useState("");
  const [ttfa, setTtfa] = useState<number | null>(null);
  const [summary, setSummary] = useState<DoneEvent | null>(null);
  const [benchmark, setBenchmark] = useState<ConcurrencyPoint[]>([]);
  const [benchmarkBusy, setBenchmarkBusy] = useState(false);
  const socketRef = useRef<WebSocket | null>(null);
  const playerRef = useRef<PcmStreamPlayer | null>(null);
  const requestIdRef = useRef<string | null>(null);
  const firstAudioAtRef = useRef<number | null>(null);
  const requestStartedAtRef = useRef<number | null>(null);

  useEffect(() => {
    checkGateway()
      .then((health) => setServiceReady(health.model_ready))
      .catch(() => setServiceReady(false));
    listVoices().then(setVoices).catch(() => setVoices([]));
    return () => {
      socketRef.current?.close();
      void playerRef.current?.stop();
    };
  }, []);

  function refreshVoices() {
    listVoices().then(setVoices).catch(() => setVoices([]));
  }

  async function synthesize() {
    setError("");
    setSummary(null);
    setTtfa(null);
    if (!text.trim()) {
      setError("Enter text to synthesize.");
      return;
    }
    if (socketRef.current && socketRef.current.readyState < WebSocket.CLOSING) {
      setError("A synthesis is already running.");
      return;
    }

    await playerRef.current?.stop();
    const player = new PcmStreamPlayer(24000);
    playerRef.current = player;
    await player.start();
    const requestId = crypto.randomUUID();
    requestIdRef.current = requestId;
    firstAudioAtRef.current = null;
    requestStartedAtRef.current = null;
    setStatus("Connecting to " + new URL(API_WS_URL).host + "…");

    const socket = openSynthesisSocket(
      { text, language, voice_id: voiceId || undefined, request_id: requestId },
      (frame) => {
        if (firstAudioAtRef.current === null && requestStartedAtRef.current !== null) {
          firstAudioAtRef.current = performance.now();
          setTtfa(firstAudioAtRef.current - requestStartedAtRef.current);
        }
        player.append(frame);
        setStatus("Streaming audio…");
      },
      async (event) => {
        setSummary(event);
        setTtfa((current) => event.ttfa_ms ?? current);
        setStatus(event.status === "complete" ? "Playing audio…" : "Cancelled");
        await player.finish();
        if (event.status === "complete") setStatus("Audio complete");
      },
      (message) => {
        setError(message);
        setStatus("Error");
      },
      () => {
        requestStartedAtRef.current = performance.now();
        setStatus("Waiting for first audio…");
      },
    );
    socketRef.current = socket;
  }

  function cancel() {
    const socket = socketRef.current;
    if (socket?.readyState === WebSocket.OPEN && requestIdRef.current) {
      socket.send(JSON.stringify({ type: "cancel", request_id: requestIdRef.current }));
      setStatus("Cancelling…");
    }
  }

  async function runBenchmark() {
    setBenchmarkBusy(true);
    setError("");
    setBenchmark([]);
    try {
      const points: ConcurrencyPoint[] = [];
      for (const concurrency of [1, 2, 4, 8]) {
        const samples = [];
        for (let round = 0; round < 3; round += 1) {
          const wave = await Promise.all(
            Array.from({ length: concurrency }, () =>
              measureSynthesis({
                text: text.trim() || "A short benchmark phrase.",
                language,
                voice_id: voiceId || undefined,
              }),
            ),
          );
          samples.push(...wave);
        }
        const values = samples.map((sample) => sample.ttfa_ms).sort((a, b) => a - b);
        points.push({
          concurrency,
          ttfaP50: values[Math.floor((values.length - 1) * 0.5)],
          ttfaP90: values[Math.ceil(values.length * 0.9) - 1],
        });
        setBenchmark([...points]);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Benchmark failed.");
    } finally {
      setBenchmarkBusy(false);
    }
  }

  const isRunning =
    status.startsWith("Connecting") ||
    status === "Waiting for first audio…" ||
    status === "Streaming audio…" ||
    status === "Cancelling…";

  return (
    <main className="shell">
      <header className="topbar">
        <Link href="/" className="brand">STREAM<span> / </span>TTS LAB</Link>
        <nav className="nav">
          <a href="#synthesize">Synthesize</a>
          <a href="#benchmark">Benchmark</a>
          <Link href="/voices">Voices</Link>
        </nav>
      </header>

      <section className="hero">
        <div className="eyebrow">Streaming inference playground</div>
        <h1>Hear the first chunk sooner.</h1>
        <p>
          Send text through the FastAPI gateway to vLLM-Omni, play PCM as it arrives,
          and compare first-audio latency under concurrent requests.
        </p>
      </section>

      <div className="grid">
        <section className="panel" id="synthesize">
          <div className="panel-header">
            <div>
              <h2>Text to speech</h2>
              <div className="panel-caption">Audio is streamed over WebSocket as PCM16.</div>
            </div>
            <span className={"status " + (serviceReady ? "ready" : "")}>
              {serviceReady === null ? "Checking model…" : serviceReady ? "Model ready" : "Model unavailable"}
            </span>
          </div>
          <div className="field">
            <label htmlFor="tts-text">Text</label>
            <textarea id="tts-text" value={text} onChange={(event) => setText(event.target.value)} maxLength={5000} />
          </div>
          <div className="row">
            <div className="field">
              <label htmlFor="voice">Voice</label>
              <select id="voice" value={voiceId} onChange={(event) => setVoiceId(event.target.value)}>
                {BUILTIN_VOICES.map((voice) => <option key={voice} value={voice}>{voice} · built-in</option>)}
                {voices.map((voice) => (
                  <option key={voice.voice_id} value={voice.voice_id}>
                    {voice.voice_id} · cloned
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="language">Language</label>
              <select id="language" value={language} onChange={(event) => setLanguage(event.target.value)}>
                {["English", "Chinese", "Japanese", "Korean", "German", "French", "Spanish", "Italian", "Portuguese", "Russian"].map((item) => (
                  <option key={item} value={item}>{item}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="actions">
            <button className="button primary" onClick={synthesize} disabled={isRunning}>Generate speech</button>
            <button className="button danger" onClick={cancel} disabled={!isRunning}>Cancel</button>
            <span className="status">{status}</span>
          </div>
          {error && <p className="status error">{error}</p>}
        </section>

        <aside className="panel">
          <div className="panel-header">
            <div>
              <h2>Request metrics</h2>
              <div className="panel-caption">TTFA is measured from request send to first audio frame.</div>
            </div>
          </div>
          <div className="stat-grid">
            <div className="stat">
              <div className="stat-label">Time to first audio</div>
              <div className="stat-value">{ttfa === null ? "—" : ttfa.toFixed(0) + " ms"}</div>
            </div>
            <div className="stat">
              <div className="stat-label">Audio chunks</div>
              <div className="stat-value">{summary?.chunks_sent ?? "—"}</div>
            </div>
            <div className="stat">
              <div className="stat-label">Total duration</div>
              <div className="stat-value">
                {summary?.total_duration_ms == null ? "—" : summary.total_duration_ms.toFixed(0) + " ms"}
              </div>
            </div>
            <div className="stat">
              <div className="stat-label">Format</div>
              <div className="stat-value" style={{ fontSize: 16 }}>{summary?.audio_format ?? "PCM16"}</div>
            </div>
          </div>
          <p className="notice" style={{ marginTop: 14 }}>
            This demo measures one gateway and model setup. Compare repeated runs on the same GPU and keep cold-start results separate.
          </p>
        </aside>
      </div>

      <section className="panel" id="benchmark" style={{ marginTop: 16 }}>
        <div className="panel-header">
          <div>
            <h2>Concurrency sweep</h2>
            <div className="panel-caption">Three rounds at each level; p50 and p90 client-observed TTFA.</div>
          </div>
          <button className="button" onClick={runBenchmark} disabled={benchmarkBusy}>
            {benchmarkBusy ? "Running…" : "Run 1 / 2 / 4 / 8"}
          </button>
        </div>
        <ConcurrencyChart points={benchmark} />
      </section>

      <footer className="footer">
        GPU model server and API gateway run separately. Configure NEXT_PUBLIC_TTS_API_URL and NEXT_PUBLIC_TTS_WS_URL when they are on different hosts.
      </footer>
    </main>
  );
}
