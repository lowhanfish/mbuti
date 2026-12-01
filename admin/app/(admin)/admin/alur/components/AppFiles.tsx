"use client";

import React from "react";
import { downloadFile } from "@/lib/api_secure";
import { swallAlert } from "@/lib/show_swall";
import { useUrlStore } from "@/store/useUrlStore";
import { Badge, Button } from "../../../_components/ui";
import type { AppFile, AppFileCheck, AppFileSource } from "../types";

const SOURCE: Record<AppFileSource, string> = { download: "Unduhan", new_tab: "Dari tab baru", print: "Dari dialog cetak" };
const CHECK: Record<AppFileCheck, { label: string; variant: "success" | "danger" | "warning" }> = {
  matched: { label: "Cocok dengan permintaan", variant: "success" },
  mismatch: { label: "Tidak cocok", variant: "danger" },
  unchecked: { label: "Belum bisa diperiksa", variant: "warning" },
};

const size = (bytes: number) => (bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`);

/** Berkas hasil dari aplikasi beserta hasil pencocokannya (E4f). */
export default function AppFiles({ files }: { files: AppFile[] }) {
  const apiBase = useUrlStore((state) => state.URL.APP);

  const save = async (file: AppFile) => {
    if (file.url.startsWith("data:")) {
      const link = document.createElement("a");
      link.href = file.url;
      link.download = file.name;
      link.click();
      return;
    }
    try {
      await downloadFile(`${apiBase}${file.url}`, file.name);
    } catch (err) {
      swallAlert(`gagal: ${err instanceof Error ? err.message : "berkas tidak bisa diunduh"}`, "error");
    }
  };

  if (!files.length) return null;
  return (
    <ul className="space-y-2" aria-label="Berkas dari aplikasi">
      {files.map((file) => (
        <li key={file.id} className="rounded-2xl border border-line bg-surface p-3 space-y-1.5">
          <p className="text-sm font-semibold text-ink break-all">{file.name}</p>
          <p className="text-[11px] text-faint">
            {SOURCE[file.source]} · {size(file.size_bytes)}
          </p>
          <Badge size="sm" variant={CHECK[file.check].variant}>
            {CHECK[file.check].label}
          </Badge>
          {file.check_detail && <p className="text-[11px] text-muted break-words">{file.check_detail}</p>}
          <Button size="sm" variant="outline" onClick={() => save(file)}>
            Unduh
          </Button>
        </li>
      ))}
    </ul>
  );
}
