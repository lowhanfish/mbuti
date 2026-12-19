"use client";

import React, { useRef, useState } from "react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "./ui";
import { Icon } from "./admin-icons";
import { confirmAlert, swallAlert } from "@/lib/show_swall";
import { useSkillAction, useUploadedSkills } from "../admin/role/hooks/formation";

/**
 * Skill berupa berkas .md (PLANNING 0.19): diunggah, ditinjau, baru dipakai sesudah disetujui.
 * Tanpa `roleId`: skill organisasi, yang berlaku per alamat aplikasi.
 */
export default function SkillPanel({ roleId, canEdit }: { roleId: string | null; canEdit: boolean }) {
  const { Skills, isLoading, error } = useUploadedSkills(roleId);
  const action = useSkillAction(roleId);
  const input = useRef<HTMLInputElement>(null);
  const [appUrl, setAppUrl] = useState("");

  const upload = async (file: File | undefined) => {
    if (input.current) input.current.value = "";
    if (!file) return;
    if (file.size > 30_000) return swallAlert("Berkas terlalu besar; paling banyak sekitar 20.000 huruf.", "error");
    const body = { filename: file.name, content: await file.text(), ...(roleId ? {} : { app_url: appUrl.trim() }) };
    action.mutate({ path: "", method: "POST", body });
  };

  const remove = async (id: string, name: string) => {
    if (await confirmAlert(`Hapus skill "${name}"?`, "Role tidak lagi membacanya.", "Ya, hapus")) {
      action.mutate({ path: `/${id}`, method: "DELETE" });
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-3">
        <CardTitle>{roleId ? "Skill unggahan" : "Skill organisasi"}</CardTitle>
        {canEdit && (
          <>
            <input ref={input} type="file" accept=".md" className="hidden" onChange={(e) => upload(e.target.files?.[0])} />
            <Button size="sm" icon={<Icon name="book" size={14} />} loading={action.isPending} disabled={!roleId && !appUrl.trim()} onClick={() => input.current?.click()}>
              Unggah berkas .md
            </Button>
          </>
        )}
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-xs text-muted leading-relaxed">
          Tulis cara kerja dalam satu berkas .md. Isinya hanya dibaca, tidak dijalankan, dan dibaca utuh setiap role bekerja sesudah disetujui. Skill bukan
          izin: mengirim dan menghapus tetap mengikuti persetujuan. Jangan menulis password, OTP, atau NIP; akun disimpan di Brankas.
        </p>
        {!roleId && canEdit && (
          <label className="block space-y-1">
            <span className="text-xs font-semibold text-muted">Alamat aplikasi (isi dulu sebelum mengunggah)</span>
            <Input value={appUrl} onChange={(e) => setAppUrl(e.target.value)} placeholder="https://ekinerja.instansi.go.id" />
            <span className="block text-[11px] text-faint">Dipakai semua role yang punya akun aplikasi ini. Bila bertentangan dengan skill role, skill role menang.</span>
          </label>
        )}
        {error && <p className="text-sm text-rose-600">{error.message}</p>}
        {!isLoading && !error && Skills.length === 0 && <p className="text-sm text-faint">Belum ada skill.</p>}
        {Skills.map((s) => (
          <div key={s.id} className="rounded-2xl border border-line bg-surface/80 p-3.5 space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-bold text-ink text-sm flex-1 min-w-0">{s.name}</p>
              <Badge size="sm" variant={s.status === "active" ? "success" : "warning"} dot>
                {s.status === "active" ? "Aktif" : "Menunggu tinjauan"}
              </Badge>
            </div>
            <p className="text-[11px] text-faint">
              {s.app_origin ? `${s.app_origin} · ` : ""}
              {s.filename}
              {s.version ? ` · versi ${s.version}` : ""}
              {s.license ? ` · lisensi ${s.license}` : ""}
            </p>
            {s.description && <p className="text-xs text-muted">{s.description}</p>}
            {s.flags.length > 0 && (
              <div className="rounded-xl border border-amber-400/50 bg-amber-50/60 p-2.5 text-[11px] text-amber-800 space-y-1">
                <p className="font-semibold">Periksa dulu kalimat berikut:</p>
                {s.flags.map((f, i) => (
                  <p key={i}>
                    “{f.text}” ({f.why})
                  </p>
                ))}
              </div>
            )}
            <details open={s.status === "draft"}>
              <summary className="text-xs font-semibold text-brand cursor-pointer">Isi petunjuk</summary>
              <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap rounded-xl bg-surface p-3 text-xs text-ink">{s.body}</pre>
            </details>
            {canEdit && (
              <div className="flex gap-2">
                {s.status === "draft" && (
                  <Button size="sm" loading={action.isPending} onClick={() => action.mutate({ path: `/${s.id}/setujui`, method: "POST" })}>
                    Setujui
                  </Button>
                )}
                <Button size="sm" variant="ghost" icon={<Icon name="trash" size={14} />} onClick={() => remove(s.id, s.name)}>
                  Hapus
                </Button>
              </div>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
