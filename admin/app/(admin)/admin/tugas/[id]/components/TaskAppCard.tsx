"use client";

import Link from "next/link";
import React from "react";
import { Badge, Card, CardContent, CardHeader, CardTitle } from "../../../../_components/ui";
import { Icon } from "../../../../_components/admin-icons";
import AppFiles from "../../../kerja-aplikasi/components/AppFiles";
import { RunStatusBadge, Screenshot } from "../../../kerja-aplikasi/components/RunParts";
import type { RunStatus } from "../../../kerja-aplikasi/types";
import type { TaskApp, TaskStatus } from "../../types";

const WAITING_LINK: Partial<Record<RunStatus, string>> = {
  waiting_otp: "Masukkan kode OTP",
  waiting_answer: "Jawab pertanyaan",
  waiting_approval: "Periksa yang akan dikirim",
};

export default function TaskAppCard({ app, status }: { app: TaskApp; status: TaskStatus }) {
  const stopped = !["queued", "running", "waiting_approval", "completed"].includes(status);
  return (
    <Card>
      <CardHeader>
        <CardTitle>Kerja di aplikasi</CardTitle>
        {app.run_status ? <RunStatusBadge status={app.run_status} /> : <Badge size="sm">{stopped ? "Tidak dijalankan" : "Menunggu giliran"}</Badge>}
      </CardHeader>
      <CardContent className="space-y-3">
        <div>
          <p className="text-sm font-semibold text-ink break-words">{app.account_name}</p>
        </div>
        {app.run_message && <p className="text-xs text-muted">{app.run_message}</p>}
        {!app.can_view && <p className="text-xs text-muted">Isi aplikasi hanya terlihat oleh penanggung jawab role, pemilik, atau admin.</p>}
        <AppFiles files={app.files} />
        {app.outputs.length > 0 && (
          <div className="space-y-1.5">
            <p className="text-[11px] font-semibold text-faint">Dibaca dari aplikasi</p>
            {app.outputs.map((v, i) => (
              <div key={`${v.label}-${i}`}>
                <p className="text-[11px] text-muted">{v.label}</p>
                <p className="max-h-40 overflow-y-auto text-sm text-ink whitespace-pre-line break-words">{v.value}</p>
              </div>
            ))}
          </div>
        )}
        <Screenshot url={app.screenshot_url} alt={`Layar terakhir ${app.account_name}`} large />
        {app.run_id && (
          <Link href={`/admin/kerja-aplikasi/${app.run_id}`} className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand hover:underline">
            {(app.run_status && WAITING_LINK[app.run_status]) || "Lihat langkah dan tangkapan layar"}
            <Icon name="arrow" size={13} />
          </Link>
        )}
      </CardContent>
    </Card>
  );
}
