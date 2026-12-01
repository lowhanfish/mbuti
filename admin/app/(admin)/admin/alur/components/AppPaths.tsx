"use client";

import React from "react";
import { confirmAlert } from "@/lib/show_swall";
import { Button, Card, CardHeader, CardTitle } from "../../../_components/ui";
import { useDeletePath, useResponsePaths } from "../hooks/crud";
import { formatDateTime } from "./RunParts";

/** Jalan pintas: langkah yang pernah berhasil, diikuti program lebih dulu (E4g). */
export default function AppPaths({ roleId, roleName, enabled }: { roleId: string; roleName: string; enabled: boolean }) {
  const { Paths } = useResponsePaths(roleId, enabled);
  const remove = useDeletePath();
  if (!enabled || !Paths) return null;

  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle>Jalan pintas</CardTitle>
          <p className="text-xs text-muted mt-0.5">
            Perintah yang sama diikuti {roleName} lewat langkah yang pernah berhasil, dan diperbarui sendiri bila layarnya berubah. Mengirim tetap menunggu persetujuan.
          </p>
        </div>
      </CardHeader>
      {Paths.length === 0 ? (
        <p className="px-6 py-5 text-sm text-muted">Belum ada jalan pintas. Terbentuk sesudah kerja di aplikasi berhasil.</p>
      ) : (
        <ul className="divide-y divide-line/70">
          {Paths.map((path) => (
            <li key={path.id} className="space-y-2 px-6 py-4">
              <p className="text-sm font-bold text-ink whitespace-pre-line break-words">{path.command}</p>
              <p className="text-[11px] text-faint">
                {path.account_name} · {path.steps.length} langkah · {path.successful_runs}× berhasil · diperbarui {formatDateTime(path.updated_at)}
              </p>
              <details>
                <summary className="text-xs font-semibold text-brand cursor-pointer">Lihat langkah</summary>
                <ol className="mt-1 list-decimal pl-5 text-xs text-muted space-y-0.5">
                  {path.steps.map((step, i) => (
                    <li key={`${i}-${step}`}>{step}</li>
                  ))}
                </ol>
              </details>
              <div className="flex justify-end">
                <Button
                  size="sm"
                  variant="ghost"
                  loading={remove.isPending}
                  onClick={async () => {
                    if (await confirmAlert("Hapus jalan pintas ini?", "Perintah berikutnya dikerjakan dengan membaca layar lagi.", "Ya, hapus")) remove.mutate(path.id);
                  }}
                >
                  Hapus
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
