"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { VoiceRecorder } from "@/components/VoiceRecorder";
import { deleteVoice, listVoices, type Voice } from "@/lib/api";

export default function VoicesPage() {
  const [voices, setVoices] = useState<Voice[]>([]);
  const [error, setError] = useState("");

  const refresh = useCallback(() => {
    listVoices()
      .then(setVoices)
      .catch((cause) => setError(cause instanceof Error ? cause.message : "Could not load voices."));
  }, []);

  useEffect(() => refresh(), [refresh]);

  async function removeVoice(voiceId: string) {
    setError("");
    try {
      await deleteVoice(voiceId);
      refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not delete voice.");
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <Link href="/" className="brand">STREAM<span> / </span>TTS LAB</Link>
        <nav className="nav"><Link href="/">Synthesize</Link><Link href="/#benchmark">Benchmark</Link></nav>
      </header>
      <section className="hero">
        <div className="eyebrow">Voice library</div>
        <h1>Enroll a voice reference.</h1>
        <p>Upload a short audio clip or record one from your microphone. Voice cloning needs the Qwen3-TTS Base checkpoint.</p>
      </section>
      <VoiceRecorder onEnrolled={refresh} />
      <section className="panel" style={{ marginTop: 16 }}>
        <div className="panel-header">
          <div>
            <h2>Stored references</h2>
            <div className="panel-caption">Reference files live on the gateway disk until deleted.</div>
          </div>
          <button className="button" onClick={refresh}>Refresh</button>
        </div>
        {error && <p className="status error">{error}</p>}
        {voices.length === 0 ? (
          <p>No enrolled voices found.</p>
        ) : (
          <div className="voice-list">
            {voices.map((voice) => (
              <div className="voice-item" key={voice.voice_id}>
                <div>
                  <div className="voice-id">{voice.voice_id}</div>
                  <div className="voice-meta">
                    {voice.reference_text || "No transcript"} · {new Date(voice.created_at).toLocaleString()}
                  </div>
                </div>
                <button className="button danger" onClick={() => removeVoice(voice.voice_id)}>Delete</button>
              </div>
            ))}
          </div>
        )}
      </section>
      <footer className="footer">Only enroll voices you have permission to clone. Delete reference clips when you no longer need them.</footer>
    </main>
  );
}
