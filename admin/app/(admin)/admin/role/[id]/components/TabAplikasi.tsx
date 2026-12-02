"use client";

import Link from "next/link";
import React from "react";
import { Card, CardContent, CardHeader, CardTitle, Skeleton } from "../../../../_components/ui";
import { Icon } from "../../../../_components/admin-icons";
import AppNotes from "../../../kerja-aplikasi/components/AppNotes";
import AppPaths from "../../../kerja-aplikasi/components/AppPaths";
import { useResponseAppAccounts } from "../../../kerja-aplikasi/hooks/crud";
import type { ResponseInterface } from "../../types";

/** Kerja di aplikasi luar: cukup beri tugas; yang dipelajari role terkumpul di sini. */
export default function TabAplikasi({ role }: { role: ResponseInterface }) {
  const { Accounts } = useResponseAppAccounts(role.id);
  const canManage = Boolean(Accounts?.can_manage);

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <div>
            <CardTitle>{role.name} bekerja di aplikasi</CardTitle>
            <p className="text-xs text-muted mt-0.5">Tidak perlu diajari lebih dulu. Role membaca manual dan layar, bertanya bila ragu, dan minta persetujuan sebelum mengirim.</p>
          </div>
        </CardHeader>
        {!Accounts ? (
          <div className="p-4">
            <Skeleton className="h-16" />
          </div>
        ) : (
          <CardContent className="space-y-3 text-sm text-muted">
            <ol className="list-decimal pl-5 space-y-1">
              <li>Simpan akun aplikasinya di tab Brankas.</li>
              <li>Unggah manualnya di Pengetahuan.</li>
              <li>Buat tugas atau tugas rutin untuk {role.name}, lalu pilih akunnya pada “Kerja di aplikasi”.</li>
            </ol>
            {!Accounts.accounts.length && <p>Belum ada akun aplikasi pada role ini.</p>}
            {canManage && Accounts.accounts.length > 0 && (
              <Link href="/admin/tugas" className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand hover:underline">
                Ke daftar tugas
                <Icon name="arrow" size={13} />
              </Link>
            )}
          </CardContent>
        )}
      </Card>
      <AppNotes roleId={role.id} roleName={role.name} enabled={canManage} />
      <AppPaths roleId={role.id} roleName={role.name} enabled={canManage} />
    </div>
  );
}
