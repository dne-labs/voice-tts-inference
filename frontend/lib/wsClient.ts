import { API_WS_URL } from "./api";

export type SynthesisRequest = {
  text: string;
  language: string;
  voice_id?: string;
  request_id: string;
};

export type DoneEvent = {
  type: "done";
  request_id: string;
  status: "complete" | "cancelled";
  sample_rate: number;
  audio_format: string;
  ttfa_ms: number | null;
  total_duration_ms: number | null;
  chunks_sent: number;
};

export type BenchmarkSample = {
  ttfa_ms: number;
  elapsed_ms: number;
};

export function openSynthesisSocket(
  request: SynthesisRequest,
  onAudio: (frame: ArrayBuffer) => void,
  onDone: (event: DoneEvent) => void,
  onError: (message: string) => void,
  onConnected?: () => void,
): WebSocket {
  const socket = new WebSocket(API_WS_URL);
  socket.binaryType = "arraybuffer";
  socket.onopen = () => {
    onConnected?.();
    socket.send(JSON.stringify(request));
  };
  socket.onmessage = (message: MessageEvent<ArrayBuffer | string>) => {
    if (message.data instanceof ArrayBuffer) {
      onAudio(message.data);
      return;
    }
    try {
      const event = JSON.parse(message.data) as DoneEvent | {
        type: "error";
        error?: { message?: string };
      };
      if (event.type === "done") onDone(event);
      else if (event.type === "error") onError(event.error?.message ?? "Synthesis failed.");
    } catch {
      onError("The gateway sent an invalid message.");
    }
  };
  socket.onerror = () => onError("Could not connect to the TTS WebSocket.");
  return socket;
}

export function measureSynthesis(
  request: Omit<SynthesisRequest, "request_id">,
  timeoutMs = 180000,
): Promise<BenchmarkSample> {
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(API_WS_URL);
    socket.binaryType = "arraybuffer";
    let startedAt: number | null = null;
    let firstAudioAt: number | null = null;
    let settled = false;
    const timeout = window.setTimeout(() => {
      finish(new Error("Synthesis timed out."));
    }, timeoutMs);

    const finish = (error?: Error, result?: BenchmarkSample) => {
      if (settled) return;
      settled = true;
      window.clearTimeout(timeout);
      socket.close();
      if (error) reject(error);
      else if (result) resolve(result);
    };

    socket.onopen = () => {
      startedAt = performance.now();
      socket.send(JSON.stringify({ ...request, request_id: crypto.randomUUID() }));
    };
    socket.onmessage = (message: MessageEvent<ArrayBuffer | string>) => {
      const now = performance.now();
      if (message.data instanceof ArrayBuffer) {
        if (firstAudioAt === null) firstAudioAt = now;
        return;
      }
      try {
        const event = JSON.parse(message.data) as DoneEvent | {
          type: "error";
          error?: { message?: string };
        };
        if (event.type === "error") {
          finish(new Error(event.error?.message ?? "Synthesis failed."));
        } else if (event.type === "done") {
          if (startedAt === null || firstAudioAt === null) {
            finish(new Error("The request completed without audio."));
            return;
          }
          finish(undefined, {
            ttfa_ms: firstAudioAt - startedAt,
            elapsed_ms: now - startedAt,
          });
        }
      } catch {
        finish(new Error("The gateway sent an invalid message."));
      }
    };
    socket.onerror = () => finish(new Error("Could not connect to the TTS WebSocket."));
    socket.onclose = () => {
      if (!settled) finish(new Error("The WebSocket closed before synthesis completed."));
    };
  });
}
