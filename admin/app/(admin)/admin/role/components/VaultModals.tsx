"use client";

import React, { useEffect, useState } from "react";
import { Button, CodeInput, Input, Modal, Textarea, codeReady } from "../../../_components/ui";
import { formatDateTime } from "../../kerja-aplikasi/components/RunParts";
import QrKeyScanner from "./QrKeyScanner";
import { useConfirmVaultAccount, useDeleteVaultAccount, useSaveVaultAccount, useSetVaultModes, useVaultAccessLog, useVaultCode } from "../hooks/vault";
import { VAULT_MAX_OTHER_URLS, type VaultAccount, type VaultCode, type VaultMode } from "../vault-types";

const ErrorText = ({ error }: { error: unknown }) =>
  error instanceof Error ? (
    <p role="alert" className="text-sm font-medium text-red-600">
      {error.message}
    </p>
  ) : null;

const originOf = (value: string) => {
  try {
    return new URL(value.trim()).origin;
  } catch {
    return "";
  }
};

export function VaultFormModal({ roleId, account, onClose }: { roleId: string; account: VaultAccount | null; onClose: () => void }) {
  const save = useSaveVaultAccount(roleId, account?.id ?? null);
  const [name, setName] = useState(account?.name ?? "");
  const [url, setUrl] = useState(account?.url ?? "");
  const [others, setOthers] = useState(account?.other_urls.join("\n") ?? "");
  const [username, setUsername] = useState(account?.username ?? "");
  const [password, setPassword] = useState("");
  const [totpKey, setTotpKey] = useState("");
  const [removeTotp, setRemoveTotp] = useState(false);
  const [code, setCode] = useState("");

  const otherUrls = others.split("\n").map((v) => v.trim()).filter(Boolean);
  // Alamat situs baru mewajibkan password diisi ulang agar tidak bisa dialihkan diam-diam
  const known = account ? new Set([account.url, ...account.other_urls].map(originOf)) : null;
  const siteChanged = known !== null && [url, ...otherUrls].some((v) => v && !known.has(originOf(v)));
  const passwordRequired = !account || siteChanged;
  const ready = name.trim() && url.trim() && username.trim() && (!passwordRequired || password) && codeReady(code);

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    save.mutate(
      { name, url, other_urls: otherUrls, username, password, totp_key: totpKey, remove_totp: removeTotp, code },
      { onSuccess: onClose }
    );
  };

  return (
    <Modal isOpen onClose={onClose} title={account ? `Ubah akun ${account.name}` : "Tambah akun aplikasi"} description="Disimpan terenkripsi. Password tidak bisa dilihat lagi setelah disimpan.">
      <form className="space-y-4" onSubmit={submit} autoComplete="off">
        <Input label="Nama aplikasi" required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} placeholder="Aplikasi Kinerja" />
        <Input
          label="Alamat halaman masuk"
          required
          type="url"
          maxLength={500}
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://aplikasi.contoh.go.id/masuk"
          helperText="Program hanya mengisi password di situs yang terdaftar di sini."
        />
        <Textarea
          label="Alamat lain yang diizinkan"
          rows={2}
          value={others}
          onChange={(e) => setOthers(e.target.value)}
          helperText={`Opsional, satu per baris (maksimal ${VAULT_MAX_OTHER_URLS}), mis. halaman masuk terpusat.`}
        />
        <Input label="Username" required maxLength={200} autoComplete="off" value={username} onChange={(e) => setUsername(e.target.value)} />
        <Input
          label={account ? "Password baru" : "Password"}
          type="password"
          autoComplete="new-password"
          required={passwordRequired}
          maxLength={500}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          helperText={siteChanged ? "Alamat situs berubah: isi ulang password." : account ? "Kosongkan bila tidak diganti." : undefined}
        />
        <Input
          label="Kunci authenticator aplikasi ini"
          autoComplete="off"
          spellCheck={false}
          maxLength={500}
          value={totpKey}
          disabled={removeTotp}
          onChange={(e) => setTotpKey(e.target.value)}
          placeholder={account?.has_totp ? "Sudah tersimpan" : "Opsional"}
          helperText="Pindai QR yang muncul saat mengaktifkan OTP (atau QR Transfer kode Google Authenticator, satu akun saja), atau tempel kunci huruf-angka. Bukan kode 6 angka."
        />
        <QrKeyScanner onKey={setTotpKey} disabled={removeTotp} />
        {account?.has_totp && (
          <label className="flex items-center gap-2 text-sm text-muted cursor-pointer">
            <input type="checkbox" checked={removeTotp} onChange={(e) => setRemoveTotp(e.target.checked)} className="w-4 h-4 accent-[var(--color-brand)]" />
            Hapus kunci authenticator yang tersimpan
          </label>
        )}
        <div className="border-t border-line pt-4">
          <CodeInput label="Kode verifikasi MBUTI Anda" value={code} onValueChange={setCode} recovery helperText="Kode dari authenticator untuk akun MBUTI, bukan aplikasi tujuan." />
        </div>
        <ErrorText error={save.error} />
        <div className="flex justify-end gap-3">
          <Button variant="ghost" onClick={onClose}>
            Batal
          </Button>
          <Button type="submit" loading={save.isPending} disabled={!ready}>
            Simpan
          </Button>
        </div>
      </form>
    </Modal>
  );
}

/** Hapus atau konfirmasi akun: cukup kode verifikasi. */
export function VaultActionModal({ roleId, account, action, onClose }: { roleId: string; account: VaultAccount; action: "delete" | "confirm"; onClose: () => void }) {
  const remove = useDeleteVaultAccount(roleId);
  const confirm = useConfirmVaultAccount(roleId);
  const mutation = action === "delete" ? remove : confirm;
  const [code, setCode] = useState("");

  return (
    <Modal
      isOpen
      onClose={onClose}
      title={action === "delete" ? `Hapus akun ${account.name}?` : `Konfirmasi akun ${account.name}`}
      description={
        action === "delete"
          ? "Username, password, dan kunci authenticator dihapus dan tidak bisa dikembalikan."
          : "Penanggung jawab role berganti. Setelah Anda konfirmasi, role boleh memakai akun ini lagi."
      }
    >
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          mutation.mutate({ id: account.id, code }, { onSuccess: onClose });
        }}
      >
        {action === "confirm" && (
          <p className="text-sm text-muted break-words">
            Pastikan alamat ini benar: <strong className="text-ink">{account.url}</strong>
          </p>
        )}
        <CodeInput label="Kode verifikasi MBUTI Anda" value={code} onValueChange={setCode} recovery autoFocus />
        <ErrorText error={mutation.error} />
        <div className="flex justify-end gap-3">
          <Button variant="ghost" onClick={onClose}>
            Batal
          </Button>
          <Button type="submit" variant={action === "delete" ? "danger" : "primary"} loading={mutation.isPending} disabled={!codeReady(code)}>
            {action === "delete" ? "Hapus" : "Konfirmasi"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

/** Kode authenticator aplikasi tujuan, mis. untuk menyelesaikan pengaktifan OTP di aplikasi itu. */
export function VaultCodeModal({ roleId, account, onClose }: { roleId: string; account: VaultAccount; onClose: () => void }) {
  const show = useVaultCode(roleId);
  const [code, setCode] = useState("");
  const [shown, setShown] = useState<VaultCode | null>(null);
  const [left, setLeft] = useState(0);

  useEffect(() => {
    if (!shown) return;
    const until = Date.now() + shown.expires_in * 1000;
    const timer = setInterval(() => {
      const seconds = Math.ceil((until - Date.now()) / 1000);
      if (seconds <= 0) {
        setShown(null);
        setCode("");
      } else setLeft(seconds);
    }, 500);
    return () => clearInterval(timer);
  }, [shown]);

  return (
    <Modal isOpen onClose={onClose} title={`Kode authenticator ${account.name}`} description="Untuk dimasukkan di aplikasi tujuan. Setiap tampilan tercatat di jejak audit.">
      {shown ? (
        <div className="text-center space-y-2">
          <p className="font-mono text-4xl font-bold tracking-[0.3em] text-ink select-all" aria-label="Kode authenticator">
            {shown.code}
          </p>
          <p className="text-sm text-muted" aria-live="polite">
            Berganti dalam {left} detik.
          </p>
        </div>
      ) : (
        <form
          className="space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            show.mutate(
              { id: account.id, code },
              {
                onSuccess: (res) => {
                  setLeft(res.data.expires_in);
                  setShown(res.data);
                },
              }
            );
          }}
        >
          <CodeInput label="Kode verifikasi MBUTI Anda" value={code} onValueChange={setCode} recovery autoFocus />
          <ErrorText error={show.error} />
          <div className="flex justify-end gap-3">
            <Button variant="ghost" onClick={onClose}>
              Batal
            </Button>
            <Button type="submit" loading={show.isPending} disabled={!codeReady(code)}>
              Tampilkan kode
            </Button>
          </div>
        </form>
      )}
    </Modal>
  );
}

const MODE_OPTIONS: Record<"access" | "change", Record<VaultMode, { label: string; hint: string }>> = {
  access: {
    ask: { label: "Tanya dulu", hint: "Role minta izin lewat WhatsApp atau aplikasi sebelum masuk. Sesudah diizinkan, sisanya berjalan sendiri." },
    auto: { label: "Otomatis", hint: "Role langsung masuk, termasuk kode OTP authenticator." },
  },
  change: {
    ask: { label: "Tanya dulu", hint: "Setiap tombol kirim, simpan, atau hapus menunggu persetujuan." },
    auto: { label: "Otomatis", hint: "Role langsung menekan tombol kirim atau simpan. Menghapus tetap ditanyakan; pembayaran tidak didukung." },
  },
};

function ModeChoice({
  legend,
  options,
  value,
  onChange,
  autoAllowed,
}: {
  legend: string;
  options: Record<VaultMode, { label: string; hint: string }>;
  value: VaultMode;
  onChange: (mode: VaultMode) => void;
  autoAllowed: boolean;
}) {
  return (
    <fieldset className="space-y-2">
      <legend className="text-sm font-semibold text-ink mb-2">{legend}</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {(["ask", "auto"] as const).map((key) => {
          const disabled = key === "auto" && !autoAllowed && value !== "auto";
          return (
            <label
              key={key}
              className={`rounded-2xl border p-3 transition-all ${disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"} ${
                value === key ? "border-brand bg-brand-soft/60 shadow-[0_0_0_3px_rgba(124,77,255,.12)]" : "border-line bg-surface hover:border-brand/40"
              }`}
            >
              <input type="radio" className="sr-only" checked={value === key} disabled={disabled} onChange={() => onChange(key)} />
              <span className="block text-sm font-semibold text-ink">{options[key].label}</span>
              <span className="block text-[11px] text-muted leading-snug mt-0.5">{options[key].hint}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/**
 * Pilihan per akun. Hanya penanggung jawab yang menyimpan akun (`canManage`) boleh memilih
 * "Otomatis", dengan kode verifikasi; pemilik dan admin hanya bisa mencabutnya.
 */
export function VaultModesModal({ roleId, account, canManage, onClose }: { roleId: string; account: VaultAccount; canManage: boolean; onClose: () => void }) {
  const save = useSetVaultModes(roleId);
  const [access, setAccess] = useState<VaultMode>(account.access_mode);
  const [change, setChange] = useState<VaultMode>(account.change_mode);
  const [code, setCode] = useState("");
  const autoAllowed = canManage && !account.locked;
  const raising = (access === "auto" && account.access_mode !== "auto") || (change === "auto" && account.change_mode !== "auto");
  const unchanged = access === account.access_mode && change === account.change_mode;

  return (
    <Modal isOpen onClose={onClose} title={`Pilihan akun ${account.name}`} description="Bawaannya tanya dulu. Setiap akses tetap dicatat, dan pilihan bisa diubah atau dicabut kapan saja.">
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate({ id: account.id, access_mode: access, change_mode: change, code: raising ? code : "" }, { onSuccess: onClose });
        }}
      >
        <ModeChoice legend="Cara akses" options={MODE_OPTIONS.access} value={access} onChange={setAccess} autoAllowed={autoAllowed} />
        <ModeChoice legend="Mengubah data" options={MODE_OPTIONS.change} value={change} onChange={setChange} autoAllowed={autoAllowed} />
        {!autoAllowed && (
          <p className="text-[11px] text-muted">
            {account.locked ? "Konfirmasi akun ini dulu sebelum memilih otomatis." : "Hanya penanggung jawab role yang menyimpan akun ini yang boleh memilih otomatis."}
          </p>
        )}
        {raising && (
          <>
            <p className="text-[11px] text-muted leading-snug">
              Akun pribadi mencatat semua tindakan atas nama pemiliknya, dan aturan sebagian aplikasi melarang akses otomatis. Pastikan Anda berhak memilih ini.
            </p>
            <CodeInput label="Kode verifikasi MBUTI Anda" value={code} onValueChange={setCode} recovery autoFocus />
          </>
        )}
        <ErrorText error={save.error} />
        <div className="flex justify-end gap-3">
          <Button variant="ghost" onClick={onClose}>
            Batal
          </Button>
          <Button type="submit" loading={save.isPending} disabled={unchanged || (raising && !codeReady(code))}>
            Simpan
          </Button>
        </div>
      </form>
    </Modal>
  );
}

/** Dua puluh akses terakhir: kapan, untuk tugas apa, dan atas izin siapa. */
export function VaultAccessModal({ roleId, account, onClose }: { roleId: string; account: VaultAccount; onClose: () => void }) {
  const { Entries, isLoading, isError, error } = useVaultAccessLog(roleId, account.id);
  return (
    <Modal isOpen onClose={onClose} title={`Catatan akses ${account.name}`} description="Setiap kali role membuka akun ini untuk sebuah tugas.">
      {isError ? (
        <ErrorText error={error} />
      ) : isLoading || !Entries ? (
        <p className="text-sm text-muted">Memuat...</p>
      ) : Entries.length === 0 ? (
        <p className="text-sm text-muted">Belum pernah diakses.</p>
      ) : (
        <ul className="divide-y divide-line/70 max-h-96 overflow-y-auto">
          {Entries.map((e) => (
            <li key={e.id} className="py-2.5 space-y-0.5">
              <p className="text-sm text-ink break-words">{e.task_title || "Tugas tanpa judul"}</p>
              <p className="text-[11px] text-faint">
                {formatDateTime(e.created_at)}
                {e.requested_by_name ? ` · diminta ${e.requested_by_name}` : ""}
                {" · "}
                {e.mode === "auto" ? "otomatis" : `diizinkan ${e.approved_by_name ?? "anggota yang sudah keluar"}`}
              </p>
            </li>
          ))}
        </ul>
      )}
      <div className="flex justify-end pt-4">
        <Button variant="ghost" onClick={onClose}>
          Tutup
        </Button>
      </div>
    </Modal>
  );
}
