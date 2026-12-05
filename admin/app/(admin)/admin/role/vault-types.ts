/** Brankas akun aplikasi luar per role (kontrak API bagian 21). */
export interface VaultAccount {
  id: string;
  name: string;
  /** Alamat halaman masuk aplikasi */
  url: string;
  /** Alamat lain yang boleh diisi program, mis. halaman masuk terpusat */
  other_urls: string[];
  /** Kosong bila Anda bukan pemilik, admin, atau penanggung jawab role */
  username: string;
  has_password: boolean;
  has_totp: boolean;
  /** Penanggung jawab role berganti: tidak dipakai program sampai dikonfirmasi */
  locked: boolean;
  /** Gagal masuk 2 kali: tidak dipakai sampai password diganti atau dikonfirmasi */
  login_failed: boolean;
  password_changed_at: string;
  /** Masuk ke aplikasi: `ask` minta izin dulu, `auto` langsung */
  access_mode: VaultMode;
  /** Kirim, simpan, hapus: `ask` minta persetujuan tiap tombol, `auto` langsung */
  change_mode: VaultMode;
  last_accessed_at: string | null;
  created_at: string;
  updated_at: string;
}

/** Bawaannya `ask`; hanya penanggung jawab yang menyimpan akun yang boleh memilih `auto` (PLANNING 0.17) */
export type VaultMode = "ask" | "auto";

export type VaultBlocker = "" | "viewer" | "no_responsible" | "not_responsible" | "two_factor_off";

export interface VaultAccess {
  can_manage: boolean;
  /** Pemilik, admin, atau penanggung jawab: melihat catatan akses dan mencabut pilihan otomatis */
  can_view_log: boolean;
  /** Alasan brankas tidak bisa diubah; kosong bila bisa */
  blocker: VaultBlocker;
  responsible_name: string | null;
}

export interface VaultResponse {
  accounts: VaultAccount[];
  access: VaultAccess;
}

export interface VaultInput {
  name: string;
  url: string;
  other_urls: string[];
  username: string;
  /** Saat mengubah: kosong berarti tidak diganti */
  password: string;
  /** Kunci authenticator aplikasi tujuan (base32, alamat otpauth://, atau ekspor Google Authenticator otpauth-migration:// berisi satu akun); kosong berarti tidak diganti */
  totp_key: string;
  /** Saat mengubah: hapus kunci authenticator yang tersimpan */
  remove_totp: boolean;
  /** Kode verifikasi dua langkah Anda */
  code: string;
}

export interface VaultModesInput {
  access_mode: VaultMode;
  change_mode: VaultMode;
  /** Wajib bila ada yang diubah ke `auto` */
  code: string;
}

/** Satu kali role membuka akun ini untuk sebuah tugas */
export interface VaultAccessEntry {
  id: string;
  created_at: string;
  /** `ask`: diizinkan dulu oleh `approved_by_name`; `auto`: langsung */
  mode: VaultMode;
  task_id: string | null;
  task_title: string;
  requested_by_name: string | null;
  approved_by_name: string | null;
}

export interface VaultCode {
  code: string;
  /** Detik sebelum kode berganti */
  expires_in: number;
  period: number;
}

export const VAULT_MAX_ACCOUNTS = 20;
export const VAULT_MAX_OTHER_URLS = 5;

export const VAULT_BLOCKER_TEXT: Record<Exclude<VaultBlocker, "">, string> = {
  viewer: "Pemantau tidak dapat mengubah brankas.",
  no_responsible: "Role ini belum punya penanggung jawab. Tetapkan di tab Profil sebelum menyimpan akun.",
  not_responsible: "Hanya penanggung jawab role yang dapat mengubah brankas.",
  two_factor_off: "Aktifkan verifikasi dua langkah di Akun Saya untuk mengubah brankas.",
};

export const VAULT_MODE_TEXT: Record<VaultMode, string> = { ask: "Tanya dulu", auto: "Otomatis" };
