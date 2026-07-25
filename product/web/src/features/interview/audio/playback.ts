import { base64ToPcm16 } from "./pcm";

export class PcmPlayback {
  private context: AudioContext | null = null;
  private nextStart = 0;
  private sources = new Set<AudioBufferSourceNode>();

  async enqueue(base64Pcm: string, sampleRate = 24_000): Promise<void> {
    this.context ??= new AudioContext({ sampleRate });
    if (this.context.state === "suspended") {
      await this.context.resume();
    }
    const pcm = base64ToPcm16(base64Pcm);
    const buffer = this.context.createBuffer(1, pcm.length, sampleRate);
    const channel = buffer.getChannelData(0);
    for (let index = 0; index < pcm.length; index += 1) {
      channel[index] = (pcm[index] ?? 0) / 32_768;
    }
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.context.destination);
    source.onended = () => this.sources.delete(source);
    this.sources.add(source);
    const startsAt = Math.max(this.context.currentTime, this.nextStart);
    source.start(startsAt);
    this.nextStart = startsAt + buffer.duration;
  }

  clear(): void {
    for (const source of this.sources) {
      try {
        source.stop();
      } catch {
        // A source that already ended needs no cleanup.
      }
    }
    this.sources.clear();
    this.nextStart = 0;
  }

  async close(): Promise<void> {
    this.clear();
    if (this.context && this.context.state !== "closed") {
      await this.context.close();
    }
    this.context = null;
  }
}
