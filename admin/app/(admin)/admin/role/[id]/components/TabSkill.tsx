"use client";

import React, { useRef } from "react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "../../../../_components/ui";
import { Icon } from "../../../../_components/admin-icons";
import { confirmAlert, swallAlert } from "@/lib/show_swall";
import { useFormation, useSkillAction, useUploadedSkills } from "../../hooks/formation";

/** Skill berupa berkas .md (PLANNING 0.19): diunggah, ditinjau, baru dipakai sesudah disetujui. */
export default function TabSkill({ roleId }: { roleId: string }) {
  const { Skills, isLoading } = useUploadedSkills(roleId);
  const { Formation } = useFormation(roleId);
  const action = useSkillAction(roleId);
  const input = useRef<HTMLInputElement>(null);
  const canEdit = Boolean(Formation?.can_edit);

  const upload = async (file: File | undefined) => {
    if (input.current) input.current.value = "";
    if (!file) return;
    if (file.size > 30_000) return swallAlert("Berkas terlalu besar; paling banyak sekitar 20.000 huruf.", "error");
    action.mutate({ path: "", method: "POST", body: { filename: file.name, content: await file.text() } });
  };

  const remove = async (id: string, name: string) => {
    if (await confirmAlert(`Hapus skill "${name}"?`, "Role tidak lagi membacanya.", "Ya, hapus")) {
      action.mutate({ path: `/${id}`, method: "DELETE" });
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-3">
        <CardTitle>Skill unggahan</CardTitle>
        {canEdit && (
          <>
            <input ref={input} type="file" accept=".md" className="hidden" onChange={(e) => upload(e.target.files?.[0])} />
            <Button size="sm" icon={<Icon name="book" size={14} />} loading={action.isPending} onClick={() => input.current?.click()}>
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
        {!isLoading && Skills.length === 0 && <p className="text-sm text-faint">Belum ada skill.</p>}
        {Skills.map((s) => (
          <div key={s.id} className="rounded-2xl border border-line bg-surface/80 p-3.5 space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-bold text-ink text-sm flex-1 min-w-0">{s.name}</p>
              <Badge size="sm" variant={s.status === "active" ? "success" : "warning"} dot>
                {s.status === "active" ? "Aktif" : "Menunggu tinjauan"}
              </Badge>
            </div>
            <p className="text-[11px] text-faint">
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
