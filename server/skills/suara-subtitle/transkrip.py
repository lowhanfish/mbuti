"""Transkrip audio ke stempel waktu per kata (JSON + JS) memakai faster-whisper lokal."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path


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


def _to_wav16k(ffmpeg: str, src: Path, dst: Path) -> float:
    dst.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            ffmpeg,
            "-nostdin",
            "-y",
            "-i",
            str(src),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(dst),
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not dst.is_file():
        raise RuntimeError(f"Gagal mengonversi audio dengan ffmpeg: {proc.stderr[-400:]}")
    with wave.open(str(dst), "rb") as w:
        return round(w.getnframes() / float(w.getframerate()), 2)


def _load_wav16k_float32(wav_path: Path):
    import array
    import numpy as np

    with wave.open(str(wav_path), "rb") as w:
        durasi = round(w.getnframes() / float(w.getframerate()), 2)
        pcm = array.array("h")
        pcm.frombytes(w.readframes(w.getnframes()))
    return durasi, np.asarray(pcm, dtype=np.float32) / 32768.0


def main() -> int:
    parser = argparse.ArgumentParser(description="Transkrip audio ke stempel waktu per kata.")
    parser.add_argument("audio", help="Path berkas audio (mis. masukan/narasi.mp3)")
    parser.add_argument("keluaran", nargs="?", default="video/transkrip.json", help="Path JSON hasil")
    parser.add_argument("--bahasa", default="id", help="Kode bahasa (default: id)")
    parser.add_argument("--model", default="small", help="Ukuran model Whisper (default: small)")
    args = parser.parse_args()

    root = _root_dir()
    src = Path(args.audio)
    if not src.is_absolute():
        src = root / src
    if not src.is_file():
        print(f"Berkas audio tidak ditemukan: {src}", file=sys.stderr)
        return 1

    out_json = Path(args.keluaran)
    if not out_json.is_absolute():
        out_json = root / out_json
    out_json.parent.mkdir(parents=True, exist_ok=True)

    cache_dir = root / "tools" / "whisper-cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HOME"] = str(cache_dir)
    os.environ["XDG_CACHE_HOME"] = str(cache_dir)

    from faster_whisper import WhisperModel

    ffmpeg = _find_ffmpeg(root)
    wav_tmp = root / ".tmp" / "transkrip-16k.wav"
    _to_wav16k(ffmpeg, src, wav_tmp)
    durasi, audio_np = _load_wav16k_float32(wav_tmp)

    model = WhisperModel(
        args.model,
        device="cpu",
        compute_type="int8",
        download_root=str(cache_dir),
    )
    segments, _ = model.transcribe(
        audio_np,
        language=args.bahasa,
        word_timestamps=True,
        vad_filter=True,
    )

    kalimat = []
    kata = []
    for seg in segments:
        teks = (seg.text or "").strip()
        if teks:
            kalimat.append({"mulai": round(seg.start, 2), "selesai": round(seg.end, 2), "teks": teks})
        for w in seg.words or []:
            tok = (w.word or "").strip()
            if tok:
                kata.append({"mulai": round(w.start, 2), "selesai": round(w.end, 2), "kata": tok})

    data = {"durasi": durasi, "kalimat": kalimat, "kata": kata}
    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    out_js = out_json.with_suffix(".js")
    out_js.write_text(
        "window.TRANSKRIP = " + json.dumps(data, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    rel_json = out_json.relative_to(root) if out_json.is_relative_to(root) else out_json
    rel_js = out_js.relative_to(root) if out_js.is_relative_to(root) else out_js
    print(f"Durasi: {durasi:.2f} detik | Jumlah kata: {len(kata)} | Keluaran: {rel_json} & {rel_js}")
    for k in kalimat:
        print(f"[{k['mulai']:05.2f}-{k['selesai']:05.2f}] {k['teks']}")

    # Saran pembagian panggung ~10-14 detik agar sinkron dengan kalimat narasi
    blok = []
    mulai_b = 0.0
    teks_b = []
    for k in kalimat:
        teks_b.append(k["teks"])
        if k["selesai"] - mulai_b >= 10.0:
            blok.append((mulai_b, k["selesai"], " ".join(teks_b)))
            mulai_b = k["selesai"]
            teks_b = []
    if teks_b:
        if blok and durasi - mulai_b < 5.0:
            m0, _, t0 = blok[-1]
            blok[-1] = (m0, durasi, t0 + " " + " ".join(teks_b))
        else:
            blok.append((mulai_b, durasi, " ".join(teks_b)))
    elif blok:
        m0, _, t0 = blok[-1]
        blok[-1] = (m0, durasi, t0)
    if blok:
        print("\nSaran pembagian panggung (~10-14 detik):")
        for idx, (a, b, ringkas) in enumerate(blok, 1):
            cuplik = ringkas if len(ringkas) <= 95 else ringkas[:92] + "..."
            print(f"P{idx} [{a:.2f}-{b:.2f}]: {cuplik}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
