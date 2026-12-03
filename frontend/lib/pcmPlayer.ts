export class PcmStreamPlayer {
  private context: AudioContext | null = null;
  private nextStartTime = 0;
  private pendingByte: number | null = null;
  private readonly sampleRate: number;

  constructor(sampleRate = 24000) {
    this.sampleRate = sampleRate;
  }

  async start(): Promise<void> {
    if (!this.context || this.context.state === "closed") {
      this.context = new AudioContext();
      this.nextStartTime = this.context.currentTime;
    }
    if (this.context.state === "suspended") await this.context.resume();
  }

  append(frame: ArrayBuffer): void {
    if (!this.context || this.context.state === "closed") return;

    const incoming = new Uint8Array(frame);
    let bytes: Uint8Array;
    if (this.pendingByte === null) {
      bytes = incoming;
    } else {
      bytes = new Uint8Array(incoming.length + 1);
      bytes[0] = this.pendingByte;
      bytes.set(incoming, 1);
      this.pendingByte = null;
    }

    if (bytes.length % 2 !== 0) {
      this.pendingByte = bytes[bytes.length - 1];
      bytes = bytes.subarray(0, bytes.length - 1);
    }
    const sampleCount = bytes.length / 2;
    if (sampleCount === 0) return;

    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const audio = this.context.createBuffer(1, sampleCount, this.sampleRate);
    const channel = audio.getChannelData(0);
    for (let i = 0; i < sampleCount; i += 1) {
      channel[i] = view.getInt16(i * 2, true) / 32768;
    }

    const source = this.context.createBufferSource();
    source.buffer = audio;
    source.connect(this.context.destination);
    const now = this.context.currentTime;
    if (this.nextStartTime < now) this.nextStartTime = now + 0.015;
    source.start(this.nextStartTime);
    this.nextStartTime += audio.duration;
  }

  async finish(): Promise<void> {
    if (!this.context || this.context.state === "closed") return;
    this.pendingByte = null;
    const remainingMs = Math.max(0, (this.nextStartTime - this.context.currentTime) * 1000);
    if (remainingMs > 0) {
      await new Promise<void>((resolve) => window.setTimeout(resolve, remainingMs));
    }
    await this.stop();
  }

  async stop(): Promise<void> {
    this.pendingByte = null;
    this.nextStartTime = 0;
    if (this.context && this.context.state !== "closed") await this.context.close();
    this.context = null;
  }
}
