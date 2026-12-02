"use client";

import React from "react";
import { Select } from "../../../_components/ui";
import { useResponseAppAccounts } from "../../kerja-aplikasi/hooks/crud";

/** Kerja di aplikasi: cukup pilih akunnya, perintahnya adalah judul dan arahan tugas. */
export default function AppSelect({ roleId, roleName, value, onChange }: { roleId: string; roleName: string; value: string; onChange: (id: string) => void }) {
  const { Accounts } = useResponseAppAccounts(roleId);
  const accounts = Accounts?.can_manage ? Accounts.accounts : [];
  // Tanpa akun yang boleh dipakai: tidak perlu ditampilkan
  if (!accounts.length) return null;

  return (
    <div className="space-y-2">
      <Select
        label="Kerja di aplikasi"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        helperText={
          value
            ? `${roleName} membaca manual dan layar, lalu mengerjakan judul dan arahan di atas. Mencari dan membaca berjalan sendiri; bila ragu ia bertanya, dan sebelum mengirim, menyimpan, atau menghapus ia meminta persetujuan. Cetakan dan unduhan dilampirkan ke tugas.`
            : "Opsional. Pilih akun agar role mengerjakan arahan ini di aplikasinya."
        }
      >
        <option value="">Tidak membuka aplikasi</option>
        {accounts.map((a) => (
          <option key={a.id} value={a.id} disabled={a.locked}>
            {a.name}
            {a.locked ? " (perlu dikonfirmasi di Brankas)" : ""}
          </option>
        ))}
      </Select>
      {value && (
        <p className="rounded-2xl border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-800">
          Isi halaman yang dibuka dan potongan manual dikirim ke model AI. Selama memakai model tier gratis, gunakan data contoh saja.
        </p>
      )}
    </div>
  );
}
