"use client";

import { useRef, useState } from "react";

import { API_BASE_URL } from "@/lib/api";

export function VoiceRecorder({ onEnrolled }: { onEnrolled: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [referenceText, setReferenceText] = useState("");
  const [consent, setConsent] = useState(false);
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  async function startRecording() {
    setMessage("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        const type = recorder.mimeType || "audio/webm";
        const extension = type.includes("ogg") ? "ogg" : "webm";
        setFile(new File(chunksRef.current, "voice-reference." + extension, { type }));
        stream.getTracks().forEach((track) => track.stop());
        setRecording(false);
      };
      recorder.start();
      setRecording(true);
    } catch {
      setMessage("Microphone access was unavailable. You can upload an audio file instead.");
    }
  }

  function stopRecording() {
    if (recorderRef.current?.state === "recording") recorderRef.current.stop();
  }

  async function enroll() {
    if (!file) {
      setMessage("Choose or record a reference clip first.");
      return;
    }
    if (!consent) {
      setMessage("Confirm you have permission to clone this voice.");
      return;
    }
    setBusy(true);
    setMessage("");
    try {
      const form = new FormData();
      form.append("audio", file);
      form.append("reference_text", referenceText);
      form.append("consent_confirmed", "true");
      const response = await fetch(API_BASE_URL + "/voices/enroll", {
        method: "POST",
        body: form,
      });
      if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(body?.detail ?? "Voice enrollment failed.");
      }
      const result = await response.json();
      setMessage("Voice enrolled: " + result.voice_id);
      setFile(null);
      setReferenceText("");
      setConsent(false);
      onEnrolled();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Voice enrollment failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <h2>Enroll a reference voice</h2>
          <div className="panel-caption">Requires a Qwen3-TTS Base checkpoint on vLLM-Omni.</div>
        </div>
      </div>
      <div className="field">
        <label htmlFor="reference-audio">Upload audio clip</label>
        <input
          id="reference-audio"
          type="file"
          accept="audio/*"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
      </div>
      <div className="actions">
        {!recording ? (
          <button className="button" type="button" onClick={startRecording}>
            Record from microphone
          </button>
        ) : (
          <button className="button danger" type="button" onClick={stopRecording}>
            Stop recording
          </button>
        )}
        <span className="status">{file?.name ?? (recording ? "Recording…" : "No clip selected")}</span>
      </div>
      <div className="field">
        <label htmlFor="reference-text">What is spoken in the clip? (optional)</label>
        <textarea
          id="reference-text"
          value={referenceText}
          onChange={(event) => setReferenceText(event.target.value)}
          placeholder="Enter the exact words spoken for stronger reference conditioning."
          maxLength={5000}
        />
      </div>
      <label className="consent">
        <input
          type="checkbox"
          checked={consent}
          onChange={(event) => setConsent(event.target.checked)}
        />
        I have permission to use this person’s voice and create a voice clone.
      </label>
      <div className="actions">
        <button className="button primary" type="button" disabled={busy || recording} onClick={enroll}>
          {busy ? "Uploading…" : "Enroll voice"}
        </button>
        <span className="status">{message}</span>
      </div>
    </section>
  );
}
