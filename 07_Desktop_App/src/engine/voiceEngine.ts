/**
 * Project CHRISTINA — Makise Kurisu Voice & Real-Time Lip-Sync Engine
 * Plays pre-synthesized Qwen3-TTS voice clips (from user's Colab model),
 * custom audio URLs/base64 from external Agents, or live Colab Gradio TTS,
 * driving real-time ParamMouthOpenY + vowel formants (ParamA/I/U/E/O) via Web Audio API.
 */

export interface VoiceEntry {
  id: string;
  category: string;
  expression: string;
  speaker: 'kurisu' | 'amadeus' | 'phone';
  language: string;
  text: string;
  subtitle: string;
  subtitleCn?: string;
  file: string;
  duration: number;
  rms_30fps: number[];
}

export interface VoiceManifest {
  model_id: string;
  gradio_endpoint?: string;
  count: number;
  voices: VoiceEntry[];
}

export interface LipSyncSample {
  openY: number;
  vowelA: number;
  vowelI: number;
  vowelU: number;
  vowelE: number;
  vowelO: number;
  speaking: boolean;
}

export class VoiceEngine {
  private manifest: VoiceManifest | null = null;
  private voiceMap = new Map<string, VoiceEntry>();
  private expressionVoiceMap = new Map<string, VoiceEntry>();

  private audioCtx: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private gainNode: GainNode | null = null;
  private currentEl: HTMLAudioElement | null = null;
  private currentSource: MediaElementAudioSourceNode | null = null;
  private freqBuf: Uint8Array<ArrayBuffer> | null = null;
  private timeBuf: Uint8Array<ArrayBuffer> | null = null;

  private activeEntry: VoiceEntry | null = null;
  private speaking = false;
  private startedAt = 0;
  private muted = false;
  private volume = 0.88;
  private smoothOpen = 0;
  private onStateChange?: (state: { speaking: boolean; subtitle: string; subtitleCn?: string; voiceId?: string; speaker?: string }) => void;

  constructor(onStateChange?: VoiceEngine['onStateChange']) {
    this.onStateChange = onStateChange;
  }

  async loadManifest(url = './voices/voices_manifest.json'): Promise<VoiceManifest | null> {
    try {
      const res = await fetch(url);
      if (!res.ok) return null;
      const data = (await res.json()) as VoiceManifest;
      this.manifest = data;
      this.voiceMap.clear();
      this.expressionVoiceMap.clear();
      for (const v of data.voices) {
        this.voiceMap.set(v.id, v);
        if (v.category === 'expression' && !this.expressionVoiceMap.has(v.expression)) {
          this.expressionVoiceMap.set(v.expression, v);
        }
      }
      return data;
    } catch {
      return null;
    }
  }

  getVoices(): VoiceEntry[] {
    return this.manifest?.voices ?? [];
  }

  getGradioEndpoint(): string {
    return this.manifest?.gradio_endpoint ?? '';
  }

  setMuted(m: boolean): void {
    this.muted = m;
    if (this.currentEl) this.currentEl.muted = m;
    if (this.gainNode) this.gainNode.gain.value = m ? 0 : this.volume;
  }

  isMuted(): boolean {
    return this.muted;
  }

  setVolume(v: number): void {
    this.volume = Math.max(0, Math.min(1, v));
    if (this.gainNode && !this.muted) this.gainNode.gain.value = this.volume;
    if (this.currentEl) this.currentEl.volume = this.volume;
  }

  private ensureAudioContext(): void {
    if (!this.audioCtx && typeof AudioContext !== 'undefined') {
      this.audioCtx = new AudioContext();
      this.analyser = this.audioCtx.createAnalyser();
      this.analyser.fftSize = 512;
      this.analyser.smoothingTimeConstant = 0.55;
      this.gainNode = this.audioCtx.createGain();
      this.gainNode.gain.value = this.muted ? 0 : this.volume;
      this.analyser.connect(this.gainNode);
      this.gainNode.connect(this.audioCtx.destination);
      this.freqBuf = new Uint8Array(this.analyser.frequencyBinCount);
      this.timeBuf = new Uint8Array(this.analyser.fftSize);
    }
    if (this.audioCtx && this.audioCtx.state === 'suspended') {
      this.audioCtx.resume().catch(() => {});
    }
  }

  stop(): void {
    if (this.currentEl) {
      try {
        this.currentEl.pause();
        this.currentEl.currentTime = 0;
        this.currentEl.src = '';
      } catch {}
      this.currentEl = null;
    }
    if (this.currentSource) {
      try {
        this.currentSource.disconnect();
      } catch {}
      this.currentSource = null;
    }
    this.speaking = false;
    this.activeEntry = null;
    this.smoothOpen = 0;
    this.onStateChange?.({ speaking: false, subtitle: '', subtitleCn: '' });
  }

  async playVoiceId(voiceId: string): Promise<boolean> {
    const entry = this.voiceMap.get(voiceId);
    if (!entry) return false;
    return this.playAudioUrl(`./voices/${entry.file}`, entry.subtitle, entry);
  }

  async playForExpression(expression: string): Promise<boolean> {
    const entry = this.expressionVoiceMap.get(expression);
    if (!entry) return false;
    return this.playVoiceId(entry.id);
  }

  async playAudioUrl(url: string, subtitle = '', entry?: VoiceEntry): Promise<boolean> {
    this.stop();
    this.activeEntry = entry ?? null;
    this.speaking = true;
    this.startedAt = performance.now();
    this.onStateChange?.({
      speaking: true,
      subtitle: subtitle || entry?.subtitle || '',
      subtitleCn: entry?.subtitleCn || '',
      voiceId: entry?.id,
      speaker: entry?.speaker ?? 'kurisu',
    });

    try {
      this.ensureAudioContext();
      const audio = new Audio(url);
      audio.crossOrigin = 'anonymous';
      audio.muted = this.muted;
      audio.volume = this.volume;
      this.currentEl = audio;

      if (this.audioCtx && this.analyser) {
        try {
          const src = this.audioCtx.createMediaElementSource(audio);
          src.connect(this.analyser);
          this.currentSource = src;
        } catch {
          // Fallback to envelope lip-sync if cross-origin media element source fails
        }
      }

      audio.onended = () => {
        if (this.currentEl === audio) {
          this.stop();
        }
      };
      audio.onerror = () => {
        if (this.currentEl === audio) {
          // Run deterministic envelope playback even if audio device is unavailable (headless QA)
          const durMs = Math.max(1500, (entry?.duration ?? 2.5) * 1000);
          setTimeout(() => {
            if (this.currentEl === audio) this.stop();
          }, durMs);
        }
      };

      await audio.play().catch(() => {
        // Autoplay or headless fallback: still animate lip-sync via precomputed rms_30fps!
        const durMs = Math.max(1500, (entry?.duration ?? 2.5) * 1000);
        setTimeout(() => {
          if (this.currentEl === audio) this.stop();
        }, durMs);
      });
      return true;
    } catch {
      this.stop();
      return false;
    }
  }

  async playBase64Audio(base64Data: string, mimeType = 'audio/mpeg', subtitle = ''): Promise<boolean> {
    const dataUrl = base64Data.startsWith('data:') ? base64Data : `data:${mimeType};base64,${base64Data}`;
    return this.playAudioUrl(dataUrl, subtitle);
  }

  sampleLipSync(dt: number): LipSyncSample {
    if (!this.speaking) {
      this.smoothOpen += (0 - this.smoothOpen) * (1 - Math.exp(-dt * 18));
      return { openY: this.smoothOpen, vowelA: 0, vowelI: 0, vowelU: 0, vowelE: 0, vowelO: 0, speaking: false };
    }

    let rawOpen = 0;
    let lowBand = 0;
    let midBand = 0;
    let highBand = 0;

    // 1. Live Web Audio FFT + RMS analysis
    if (this.analyser && this.timeBuf && this.freqBuf && this.currentEl && !this.currentEl.paused) {
      this.analyser.getByteTimeDomainData(this.timeBuf);
      this.analyser.getByteFrequencyData(this.freqBuf);
      let sumSq = 0;
      for (let i = 0; i < this.timeBuf.length; i++) {
        const v = (this.timeBuf[i] - 128) / 128;
        sumSq += v * v;
      }
      const rms = Math.sqrt(sumSq / this.timeBuf.length);
      rawOpen = Math.min(1, rms * 5.2);

      // Rough vowel formant energy bands (24kHz-48kHz sample rate -> ~93 Hz per bin)
      for (let i = 2; i < 10; i++) lowBand += this.freqBuf[i];
      for (let i = 10; i < 28; i++) midBand += this.freqBuf[i];
      for (let i = 28; i < 60; i++) highBand += this.freqBuf[i];
      lowBand /= 8 * 255;
      midBand /= 18 * 255;
      highBand /= 32 * 255;
    }

    // 2. Deterministic precomputed 30fps RMS envelope fallback (guarantees synced mouth even when muted/headless)
    if (rawOpen < 0.02 && this.activeEntry && this.activeEntry.rms_30fps.length > 0) {
      const elapsedSec = (performance.now() - this.startedAt) / 1000;
      const idx = Math.floor(elapsedSec * 30);
      if (idx >= 0 && idx < this.activeEntry.rms_30fps.length) {
        rawOpen = this.activeEntry.rms_30fps[idx];
        const ph = elapsedSec * 7.5;
        lowBand = rawOpen * (0.5 + 0.5 * Math.sin(ph));
        midBand = rawOpen * (0.5 + 0.5 * Math.cos(ph * 1.3));
        highBand = rawOpen * (0.4 + 0.4 * Math.sin(ph * 2.1));
      }
    }

    const rate = 1 - Math.exp(-dt * 24);
    this.smoothOpen += (rawOpen - this.smoothOpen) * rate;
    const o = this.smoothOpen;
    return {
      openY: o,
      vowelA: Math.min(1, o * (0.55 + midBand * 0.7)),
      vowelI: Math.min(1, o * highBand * 1.2),
      vowelU: Math.min(1, o * lowBand * 1.1),
      vowelE: Math.min(1, o * (midBand + highBand) * 0.65),
      vowelO: Math.min(1, o * (lowBand + midBand) * 0.7),
      speaking: true,
    };
  }
}
