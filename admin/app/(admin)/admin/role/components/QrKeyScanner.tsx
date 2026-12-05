"use client";

import React, { useEffect, useRef, useState } from "react";
import { Button } from "../../../_components/ui";

/**
 * Membaca QR kunci authenticator dari kamera atau gambar, di peramban ini saja (BarcodeDetector
 * bawaan Chrome). Gambar dan video tidak disimpan atau diunggah; hanya teks kuncinya yang diisikan
 * ke kolom, lalu ikut tersimpan terenkripsi saat formulir brankas disimpan.
 */

interface DetectedBarcode {
  rawValue: string;
}
interface BarcodeDetectorLike {
  detect(source: CanvasImageSource | ImageBitmap): Promise<DetectedBarcode[]>;
}
type DetectorConstructor = new (options: { formats: string[] }) => BarcodeDetectorLike;

const detectorClass = (): DetectorConstructor | null =>
  typeof window !== "undefined" && "BarcodeDetector" in window
    ? ((window as unknown as { BarcodeDetector: DetectorConstructor }).BarcodeDetector ?? null)
    : null;

const UNSUPPORTED = "Peramban ini belum bisa membaca QR. Pakai Chrome, atau tempel teks kuncinya.";
const NOT_A_KEY = "QR ini bukan kunci OTP. Pindai QR saat mengaktifkan OTP, atau QR Transfer kode Google Authenticator.";
const SCAN_EVERY_MS = 300;

/** Hanya isi QR yang memang kunci OTP yang diterima. */
const keyOf = (codes: DetectedBarcode[]) => codes.map((c) => c.rawValue.trim()).find((v) => /^otpauth(-migration)?:\/\//i.test(v)) ?? null;

export default function QrKeyScanner({ onKey, disabled }: { onKey: (key: string) => void; disabled?: boolean }) {
  const [camera, setCamera] = useState(false);
  const [message, setMessage] = useState("");
  const video = useRef<HTMLVideoElement>(null);
  const file = useRef<HTMLInputElement>(null);

  // Kamera dimatikan begitu kunci terbaca, jendela ditutup, atau tombol Tutup ditekan
  useEffect(() => {
    if (!camera) return;
    // Dukungan sudah diperiksa saat tombol kamera ditekan
    const Detector = detectorClass();
    if (!Detector) return;
    const detector = new Detector({ formats: ["qr_code"] });
    let stream: MediaStream | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let stopped = false;

    const scan = async () => {
      if (stopped) return;
      const element = video.current;
      if (element && element.readyState >= 2) {
        try {
          const codes = await detector.detect(element);
          const key = keyOf(codes);
          if (key) {
            onKey(key);
            setMessage("Kunci terbaca dan sudah diisikan.");
            setCamera(false);
            return;
          }
          if (codes.length) setMessage(NOT_A_KEY);
        } catch {
          // Bingkai yang gagal dibaca dilewati
        }
      }
      timer = setTimeout(scan, SCAN_EVERY_MS);
    };

    navigator.mediaDevices
      ?.getUserMedia({ video: { facingMode: "environment" }, audio: false })
      .then((s) => {
        if (stopped) {
          s.getTracks().forEach((t) => t.stop());
          return;
        }
        stream = s;
        if (video.current) {
          video.current.srcObject = s;
          void video.current.play();
        }
        setMessage("Arahkan QR ke kamera.");
        scan();
      })
      .catch(() => {
        setMessage("Kamera tidak bisa dibuka. Izinkan kamera untuk situs ini, atau unggah gambar QR.");
        setCamera(false);
      });

    return () => {
      stopped = true;
      clearTimeout(timer);
      stream?.getTracks().forEach((t) => t.stop());
    };
  }, [camera, onKey]);

  const toggleCamera = () => {
    if (!camera && !detectorClass()) {
      setMessage(UNSUPPORTED);
      return;
    }
    setMessage("");
    setCamera(!camera);
  };

  const readImage = async (chosen: File | undefined) => {
    if (!chosen) return;
    const Detector = detectorClass();
    if (!Detector) {
      setMessage(UNSUPPORTED);
      return;
    }
    try {
      const bitmap = await createImageBitmap(chosen);
      const key = keyOf(await new Detector({ formats: ["qr_code"] }).detect(bitmap));
      bitmap.close();
      if (key) {
        onKey(key);
        setMessage("Kunci terbaca dan sudah diisikan. Hapus gambar QR itu dari perangkat Anda.");
      } else setMessage(NOT_A_KEY);
    } catch {
      setMessage("Gambar tidak bisa dibaca. Coba foto yang lebih jelas.");
    } finally {
      if (file.current) file.current.value = "";
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        <Button size="sm" variant="outline" disabled={disabled} onClick={toggleCamera}>
          {camera ? "Tutup kamera" : "Pindai QR dengan kamera"}
        </Button>
        <Button size="sm" variant="ghost" disabled={disabled || camera} onClick={() => file.current?.click()}>
          Unggah gambar QR
        </Button>
        <input ref={file} type="file" accept="image/*" className="hidden" onChange={(e) => void readImage(e.target.files?.[0])} />
      </div>
      {camera && (
        <video ref={video} muted playsInline className="w-full max-h-64 rounded-2xl bg-black object-contain" aria-label="Pratinjau kamera untuk memindai QR" />
      )}
      {message && (
        <p className="text-[11px] text-muted" aria-live="polite">
          {message}
        </p>
      )}
    </div>
  );
}
