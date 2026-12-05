import type { VaultAccessEntry, VaultMode } from "@/app/(admin)/admin/role/vault-types";

/** Brankas akun data contoh. Password tidak disimpan di peramban, hanya penandanya. */
export interface MockVaultAccount {
  id: string;
  organization_id: string;
  agent_id: string;
  name: string;
  url: string;
  other_urls: string[];
  username: string;
  has_totp: boolean;
  login_failed?: boolean;
  /** Penanggung jawab saat akun disimpan atau dikonfirmasi */
  responsible_member_id: string;
  password_changed_at: string;
  access_mode: VaultMode;
  change_mode: VaultMode;
  last_accessed_at: string | null;
  /** Terbaru di depan */
  access_log: VaultAccessEntry[];
  created_at: string;
  updated_at: string;
}

/** `skema://host[:port]`, atau null bila alamatnya tidak bisa dipakai. */
export const originOf = (value: string) => {
  try {
    const url = new URL(value.trim());
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) return null;
    return url.origin;
  } catch {
    return null;
  }
};
