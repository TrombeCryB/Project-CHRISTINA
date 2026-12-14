#!/usr/bin/env python3
"""
Fetch all 32 Makise Kurisu expression & event voice clips directly from the user's
running Colab Qwen3-TTS Gradio endpoint over HTTP/1.1 (curl / urllib), normalize,
compute 30fps lip-sync RMS + vowel band energy, and build voices_manifest.json.
"""

import os
import sys
import json
import time
import subprocess
import numpy as np

ROOT = "/Users/trombe/kurisudesktoppet/Project_CHRISTINA"
GRADIO_BASE = "https://aadcae2b3627ebd152.gradio.live"
LINES_PATH = f"{ROOT}/08_Automation/kurisu_voice_lines.json"
OUT_DIR = f"{ROOT}/06_Runtime_Models/voices"
WAV_DIR = f"{ROOT}/06_Runtime_Models/voices/wav"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WAV_DIR, exist_ok=True)


def call_gradio_tts(text, speaker, language):
    payload = json.dumps({"data": [text, speaker, language]}, ensure_ascii=False)
    # Step 1: POST /gradio_api/call/synthesize -> {"event_id": "..."}
    p1 = subprocess.run(
        [
            "curl", "-sS", "--http1.1", "--max-time", "30",
            "-X", "POST", f"{GRADIO_BASE}/gradio_api/call/synthesize",
            "-H", "Content-Type: application/json",
            "-d", payload,
        ],
        capture_output=True, text=True, check=True,
    )
    resp = json.loads(p1.stdout)
    event_id = resp["event_id"]

    # Step 2: GET SSE stream /gradio_api/call/synthesize/<event_id>
    p2 = subprocess.run(
        [
            "curl", "-sS", "--http1.1", "--max-time", "120",
            f"{GRADIO_BASE}/gradio_api/call/synthesize/{event_id}",
        ],
        capture_output=True, text=True, check=True,
    )
    # Parse SSE lines for "event: complete" -> next "data: [...]"
    audio_url = None
    lines = p2.stdout.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("event: complete") and i + 1 < len(lines):
            data_line = lines[i + 1]
            if data_line.startswith("data: "):
                arr = json.loads(data_line[6:])
                if arr and isinstance(arr[0], dict):
                    audio_url = arr[0].get("url") or (
                        f"{GRADIO_BASE}/gradio_api/file={arr[0]['path']}" if arr[0].get("path") else None
                    )
        elif line.startswith("event: error"):
            raise RuntimeError(f"Gradio error: {lines[i+1] if i+1 < len(lines) else line}")
    if not audio_url:
        raise RuntimeError(f"No audio URL returned in SSE: {p2.stdout[:400]}")
    return audio_url


def read_wav_pcm(wav_path):
    """Read normalized mono float32 samples + sample rate via ffmpeg raw PCM pipe."""
    sr = 24000
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", wav_path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "pipe:1"],
        capture_output=True, check=True,
    )
    samples = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    return samples, sr


def main():
    force = "--force" in sys.argv
    spec = json.load(open(LINES_PATH, encoding="utf-8"))
    voices = spec["voices"]
    manifest_entries = []
    t_start = time.time()

    for idx, v in enumerate(voices):
        vid = v["id"]
        wav_raw = os.path.join(WAV_DIR, f"{vid}_raw.wav")
        wav_norm = os.path.join(WAV_DIR, f"{vid}.wav")
        mp3_path = os.path.join(OUT_DIR, f"{vid}.mp3")

        if (not force) and os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 4000 and os.path.exists(wav_norm):
            print(f"[{idx+1}/{len(voices)}] {vid} CACHED", flush=True)
        else:
            t0 = time.time()
            last_err = None
            for attempt in range(3):
                try:
                    audio_url = call_gradio_tts(v["text"], v["speaker"], v["language"])
                    subprocess.run(
                        ["curl", "-sS", "--http1.1", "--max-time", "60", "-L", audio_url, "-o", wav_raw],
                        check=True,
                    )
                    if os.path.getsize(wav_raw) < 1000:
                        raise RuntimeError(f"Downloaded WAV too small: {os.path.getsize(wav_raw)}")
                    # Normalize loudness + export crisp WAV & 128kbps MP3
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-v", "error", "-i", wav_raw,
                            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                            "-ar", "24000", "-ac", "1", wav_norm,
                        ],
                        check=True,
                    )
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-v", "error", "-i", wav_norm,
                            "-codec:a", "libmp3lame", "-b:a", "128k", "-ac", "1", mp3_path,
                        ],
                        check=True,
                    )
                    os.remove(wav_raw)
                    print(f"[{idx+1}/{len(voices)}] {vid} ({v['expression']}/{v['speaker']}) OK in {time.time()-t0:.1f}s ({os.path.getsize(mp3_path)//1024} KB)", flush=True)
                    last_err = None
                    break
                except Exception as e:
                    last_err = e
                    print(f"  retry {attempt+1} for {vid}: {e}", flush=True)
                    time.sleep(2)
            if last_err:
                raise last_err

        # Compute 30fps RMS lip-sync envelope for deterministic fallback + instant sync
        samples, sr = read_wav_pcm(wav_norm)
        hop = max(1, sr // 30)
        rms_frames = []
        for s in range(0, len(samples), hop):
            seg = samples[s:s + hop]
            rms = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
            rms_frames.append(round(min(1.0, rms * 4.2), 3))
        dur = round(len(samples) / sr, 3)

        manifest_entries.append({
            "id": vid,
            "category": v["category"],
            "expression": v["expression"],
            "speaker": v["speaker"],
            "language": v["language"],
            "text": v["text"],
            "subtitle": v["subtitle"],
            "subtitleCn": v.get("subtitleCn", ""),
            "file": f"{vid}.mp3",
            "wav": f"wav/{vid}.wav",
            "duration": dur,
            "rms_30fps": rms_frames,
        })

    manifest = {
        "model_id": spec["model_id"],
        "gradio_endpoint": GRADIO_BASE,
        "count": len(manifest_entries),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "voices": manifest_entries,
    }
    mpath = os.path.join(OUT_DIR, "voices_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"VOICES_ALL_DONE count={len(manifest_entries)} total_time={time.time()-t_start:.1f}s -> {mpath}", flush=True)


if __name__ == "__main__":
    main()
