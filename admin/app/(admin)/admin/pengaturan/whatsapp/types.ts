/** Sama dengan `schema.py` di backend `admin/whatsapp` (kontrak bagian 22). */

export interface NumberItem {
  id: string;
  member_id: string;
  member_name: string;
  phone: string;
  label: string;
  status: "pending" | "verified";
  verified_at: string | null;
  is_mine: boolean;
}

export interface RoleRule {
  agent_id: string;
  agent_name: string;
  agent_title: string;
  owner_member_id: string | null;
  owner_name: string | null;
  number_id: string | null;
  number_phone: string | null;
  owner_gate: boolean;
  can_edit: boolean;
}

export interface Summary {
  channel: "mock" | "unofficial" | "official";
  /** Pesan tiruan hanya tercatat di aplikasi; masuknya disimulasikan dari halaman ini */
  simulator: boolean;
  numbers: NumberItem[];
  roles: RoleRule[];
  open_requests: number;
}

export interface RequestItem {
  id: string;
  approval_id: string;
  code: string;
  task_id: string;
  task_title: string;
  agent_name: string;
  member_name: string;
  version: number;
  status: "open" | "decided" | "superseded" | "cancelled";
  reminders: number;
  created_at: string;
  decided_at: string | null;
}

export interface MessageItem {
  id: string;
  direction: "in" | "out";
  phone: string;
  body: string;
  status: string;
  outcome: string | null;
  provider_ref: string | null;
  request_code: string | null;
  created_at: string;
}

export interface SimulatedResult {
  reply: string | null;
  handled: boolean;
}

export const CHANNEL_LABEL: Record<Summary["channel"], string> = {
  mock: "Kanal tiruan (uji)",
  unofficial: "WhatsApp tidak resmi (layanan Baileys)",
  official: "WhatsApp Business Platform (resmi)",
};

export const REQUEST_STATUS_LABEL: Record<RequestItem["status"], string> = {
  open: "Menunggu",
  decided: "Sudah diputuskan",
  superseded: "Diganti versi baru",
  cancelled: "Dibatalkan",
};

/** Nomor gateway pada kanal tidak resmi; QR terisi selama menunggu dipindai. */
export interface GatewayStatus {
  state: "offline" | "starting" | "waiting" | "connected";
  phone: string | null;
  /** Gambar QR (data URI SVG) */
  qr_svg: string | null;
}
