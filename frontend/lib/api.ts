export const API_BASE_URL =
  process.env.NEXT_PUBLIC_TTS_API_URL ?? "http://127.0.0.1:8000";

export const API_WS_URL =
  process.env.NEXT_PUBLIC_TTS_WS_URL ?? "ws://127.0.0.1:8000/ws/synthesize";

export type Voice = {
  voice_id: string;
  reference_text: string | null;
  created_at: string;
};

export async function listVoices(): Promise<Voice[]> {
  const response = await fetch(API_BASE_URL + "/voices", { cache: "no-store" });
  if (!response.ok) throw new Error("Could not load voices (" + response.status + ").");
  return response.json();
}

export async function deleteVoice(voiceId: string): Promise<void> {
  const response = await fetch(
    API_BASE_URL + "/voices/" + encodeURIComponent(voiceId),
    { method: "DELETE" },
  );
  if (!response.ok) throw new Error("Could not delete voice (" + response.status + ").");
}

export async function checkGateway(): Promise<{ status: string; model_ready: boolean }> {
  const response = await fetch(API_BASE_URL + "/health", { cache: "no-store" });
  if (!response.ok) throw new Error("Gateway health check failed (" + response.status + ").");
  return response.json();
}
