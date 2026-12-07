"""Sintesis backsound ringan & SFX lalu campur dengan audio narasi memakai FFmpeg."""

import array
import json
import math
import random
import shutil
import subprocess
import sys
import wave
from pathlib import Path

SR = 44100


def _root_dir() -> Path:
    return Path(__file__).resolve().parents[2]


def _find_ffmpeg(root: Path) -> str:
    candidates = sorted((root / "tools").glob("node_modules/@ffmpeg-installer/*/ffmpeg"))
    if candidates:
        return str(candidates[0])
    for extra in (
        root / "node_modules" / "ffmpeg-static" / "ffmpeg",
        root / "tools" / "node_modules" / "ffmpeg-static" / "ffmpeg",
    ):
        if extra.is_file():
            return str(extra)
    found = shutil.which("ffmpeg")
    if found:
        return found
    raise RuntimeError("FFmpeg tidak ditemukan. Jalankan bash skill/video-html/setup.sh dulu.")


def _probe_duration(ffmpeg: str, audio_path: Path) -> float:
    proc = subprocess.run([ffmpeg, "-i", str(audio_path)], capture_output=True, text=True, check=False)
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:", 1)[1].split(",", 1)[0].strip()
            h, m, s = part.split(":")
            return round(int(h) * 3600 + int(m) * 60 + float(s), 2)
    raise RuntimeError(f"Durasi audio tidak terbaca dari {audio_path}")


def _midi_hz(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _add_note(buf: list[float], t0: float, dur: float, freq: float, amp: float, mode: str = "marimba") -> None:
    i0 = max(0, int(t0 * SR))
    n = min(len(buf) - i0, int(dur * SR))
    if n <= 0:
        return
    two_pi = 2.0 * math.pi
    for i in range(n):
        t = i / SR
        att = min(1.0, t / 0.012)
        if mode == "retro":
            env = att * math.exp(-t * 5.0)
            sig = 0.6 * (1.0 if math.sin(two_pi * freq * t) >= 0 else -1.0) + 0.4 * math.sin(
                two_pi * freq * 2.0 * t
            )
            sig *= 0.45
        elif mode == "piano":
            env = att * math.exp(-t * 2.2)
            sig = 0.75 * math.sin(two_pi * freq * t) + 0.25 * math.sin(two_pi * freq * 2.0 * t)
        else:  # marimba / korporat
            env = att * math.exp(-t * 6.5)
            sig = 0.8 * math.sin(two_pi * freq * t) + 0.2 * math.sin(two_pi * freq * 3.98 * t)
        buf[i0 + i] += sig * env * amp


def _synth_backsound(buf: list[float], durasi: float, gaya: str, volume: float) -> None:
    if not gaya or gaya == "tidak":
        return
    # Progresi C - G - Am - F (dalam MIDI)
    chords = [
        (48, [60, 64, 67, 72]),
        (43, [55, 59, 62, 67]),
        (45, [57, 60, 64, 69]),
        (41, [53, 57, 60, 65]),
    ]
    step = 0.25 if gaya in ("ceria", "retro") else 0.35
    mode = "retro" if gaya == "retro" else ("piano" if gaya == "santai" else "marimba")
    rng = random.Random(42)
    mel_idx = [0, 2, 1, 3, 2, 3, 1, 2]
    t = 0.0
    tick = 0
    while t < durasi:
        bass_midi, notes = chords[(tick // 8) % len(chords)]
        if tick % 4 == 0:
            _add_note(buf, t, step * 1.8, _midi_hz(bass_midi), volume * 0.65, "piano")
        if gaya == "santai":
            if tick % 4 == 0:
                for m in notes[:3]:
                    _add_note(buf, t, step * 3.5, _midi_hz(m), volume * 0.25, "piano")
        else:
            note_m = notes[mel_idx[tick % len(mel_idx)]]
            _add_note(buf, t, step * 1.4, _midi_hz(note_m), volume * 0.45, mode)
            if gaya == "ceria" and tick % 2 == 1:
                # Ketukan shaker ringan
                i0 = int(t * SR)
                n_s = min(len(buf) - i0, int(0.04 * SR))
                for k in range(n_s):
                    env = math.exp(-(k / SR) * 90.0)
                    buf[i0 + k] += (rng.random() * 2.0 - 1.0) * env * volume * 0.14
        t += step
        tick += 1

    # Fade in 0.5 detik dan fade out 1.5 detik
    fi = min(len(buf), int(0.5 * SR))
    fo = min(len(buf), int(1.5 * SR))
    for i in range(fi):
        buf[i] *= i / float(fi)
    for i in range(fo):
        idx = len(buf) - 1 - i
        if idx >= 0:
            buf[idx] *= i / float(fo)


def _add_sfx(buf: list[float], t0: float, jenis: str, volume: float) -> None:
    i0 = max(0, int(t0 * SR))
    if i0 >= len(buf):
        return
    rng = random.Random(int(t0 * 100) + len(jenis))
    two_pi = 2.0 * math.pi

    if jenis in ("whoosh", "swoosh", "kertas"):
        dur = 0.42 if jenis == "whoosh" else (0.32 if jenis == "swoosh" else 0.26)
        n = min(len(buf) - i0, int(dur * SR))
        lp = 0.0
        for i in range(n):
            u = i / float(n)
            env = math.sin(math.pi * u) ** 1.4
            noise = rng.random() * 2.0 - 1.0
            alpha = 0.08 + 0.25 * math.sin(math.pi * u)
            lp = lp + alpha * (noise - lp)
            tone = math.sin(two_pi * (220.0 + 360.0 * u) * (i / SR)) * 0.25
            sig = (noise - lp if jenis == "kertas" else lp * 1.8) + tone
            buf[i0 + i] += sig * env * volume
    elif jenis in ("pop", "klik", "boing"):
        dur = 0.16 if jenis != "boing" else 0.36
        n = min(len(buf) - i0, int(dur * SR))
        f0 = 320.0 if jenis == "pop" else (900.0 if jenis == "klik" else 190.0)
        f1 = 760.0 if jenis == "pop" else (420.0 if jenis == "klik" else 520.0)
        phase = 0.0
        for i in range(n):
            u = i / float(n)
            freq = f0 + (f1 - f0) * (u if jenis != "boing" else math.sin(u * math.pi * 1.5))
            phase += two_pi * max(80.0, freq) / SR
            env = min(1.0, (i / SR) / 0.005) * math.exp(-u * (5.5 if jenis != "boing" else 3.5))
            buf[i0 + i] += math.sin(phase) * env * volume
    else:  # ding / kilat
        dur = 0.55 if jenis == "ding" else 0.45
        n = min(len(buf) - i0, int(dur * SR))
        f_a, f_b = (1046.5, 1568.0) if jenis == "ding" else (880.0, 1318.5)
        for i in range(n):
            t = i / SR
            env = min(1.0, t / 0.006) * math.exp(-t * 6.0)
            sig = 0.65 * math.sin(two_pi * f_a * t) + 0.35 * math.sin(two_pi * f_b * t)
            buf[i0 + i] += sig * env * volume


def _auto_sfx(transkrip_path: Path | None, durasi: float) -> list[dict]:
    sfx = [{"t": 0.15, "jenis": "pop", "volume": 0.4}]
    if transkrip_path and transkrip_path.is_file():
        data = json.loads(transkrip_path.read_text(encoding="utf-8"))
        jenis_list = ["whoosh", "pop", "swoosh", "ding", "kertas", "boing"]
        last_t = 0.15
        idx = 0
        for kal in data.get("kalimat") or []:
            t_kal = float(kal.get("mulai") or 0)
            if t_kal - last_t >= 7.0 and t_kal < durasi - 3.5:
                sfx.append({"t": round(t_kal, 2), "jenis": jenis_list[idx % len(jenis_list)], "volume": 0.42})
                last_t = t_kal
                idx += 1
    sfx.append({"t": round(max(0.5, durasi - 2.5), 2), "jenis": "ding", "volume": 0.45})
    return sfx


def _parse_args(argv: list[str], root: Path) -> dict | None:
    if not argv:
        return None
    if not argv[0].startswith("--"):
        cfg_path = Path(argv[0])
        if not cfg_path.is_absolute():
            cfg_path = root / cfg_path
        return json.loads(cfg_path.read_text(encoding="utf-8"))
    import argparse

    parser = argparse.ArgumentParser(description="Campur narasi, backsound, dan SFX.")
    parser.add_argument("--narasi", default=None)
    parser.add_argument("--keluaran", "--output", dest="keluaran", default="video/audio-mix.m4a")
    parser.add_argument("--transkrip", default=None)
    parser.add_argument("--backsound", default="ceria")
    parser.add_argument("--volume-backsound", dest="volume_backsound", type=float, default=0.14)
    parser.add_argument("--durasi", type=float, default=0.0)
    ns = parser.parse_args(argv)
    return vars(ns)


def main() -> int:
    root = _root_dir()
    cfg = _parse_args(sys.argv[1:], root)
    if cfg is None:
        print(
            "Pemakaian: python3 skill/suara-subtitle/audio.py video/audio.json\n"
            "  atau: python3 skill/suara-subtitle/audio.py --narasi masukan/narasi.mp3 --output video/audio-mix.m4a --transkrip video/transkrip.json",
            file=sys.stderr,
        )
        return 2

    ffmpeg = _find_ffmpeg(root)
    narasi = cfg.get("narasi")
    narasi_path = (root / narasi) if (narasi and not Path(narasi).is_absolute()) else (Path(narasi) if narasi else None)
    if narasi_path and not narasi_path.is_file():
        print(f"Berkas narasi tidak ditemukan: {narasi_path}", file=sys.stderr)
        return 1

    durasi = float(cfg.get("durasi") or 0)
    if durasi <= 0 and narasi_path:
        durasi = _probe_duration(ffmpeg, narasi_path)
    if durasi <= 0:
        print("Durasi audio tidak ditentukan.", file=sys.stderr)
        return 1

    transkrip = cfg.get("transkrip")
    if transkrip:
        transkrip_path = (root / transkrip) if not Path(transkrip).is_absolute() else Path(transkrip)
    else:
        default_t = root / "video" / "transkrip.json"
        transkrip_path = default_t if default_t.is_file() else None

    sfx_list = list(cfg.get("sfx") or [])
    if not sfx_list:
        sfx_list = _auto_sfx(transkrip_path, durasi)

    buf = [0.0] * int(math.ceil(durasi * SR))
    _synth_backsound(
        buf,
        durasi,
        str(cfg.get("backsound") or "ceria"),
        float(cfg.get("volume_backsound") if cfg.get("volume_backsound") is not None else 0.14),
    )
    for item in sfx_list:
        _add_sfx(
            buf,
            float(item.get("t", 0)),
            str(item.get("jenis") or "pop"),
            float(item.get("volume") if item.get("volume") is not None else 0.45),
        )

    pcm = array.array("h", (int(max(-1.0, min(1.0, math.tanh(s))) * 32767) for s in buf))
    tmp_wav = root / ".tmp" / "latar-sfx.wav"
    tmp_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(tmp_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    out_val = cfg.get("keluaran") or cfg.get("output") or "video/audio-mix.m4a"
    out_path = Path(out_val)
    if not out_path.is_absolute():
        out_path = root / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if narasi_path:
        cmd = [
            ffmpeg, "-y", "-i", str(narasi_path), "-i", str(tmp_wav),
            "-filter_complex",
            "[0:a]aformat=sample_rates=44100:channel_layouts=stereo[a0];"
            "[1:a]aformat=sample_rates=44100:channel_layouts=stereo[a1];"
            "[a0][a1]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "192k", str(out_path),
        ]
    else:
        cmd = [ffmpeg, "-y", "-i", str(tmp_wav), "-c:a", "aac", "-b:a", "192k", str(out_path)]

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out_path.is_file():
        print(f"Gagal menggabungkan audio: {proc.stderr[-500:]}", file=sys.stderr)
        return 1

    rel_out = out_path.relative_to(root) if out_path.is_relative_to(root) else out_path
    print(f"Audio siap: {rel_out} ({durasi:.2f} detik, backsound={cfg.get('backsound') or 'ceria'}, sfx={len(sfx_list)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
