/** WhatsApp, catatan persetujuan, unduhan, dan peringatan tanggung jawab (data contoh, kontrak bagian 22). */
import type { MockDatabase } from "./seed";

export interface MockWaNumber {
  id: string;
  organization_id: string;
  member_id: string;
  phone: string;
  label: string;
  status: "pending" | "verified";
  verified_at: string | null;
  /** Kode verifikasi yang "terkirim"; hanya ada di data contoh */
  code: string | null;
}

export interface MockWaRequest {
  id: string;
  organization_id: string;
  approval_id: string;
  code: string;
  task_id: string;
  task_title: string;
  agent_name: string;
  member_id: string;
  version: number;
  status: "open" | "decided" | "superseded" | "cancelled";
  reminders: number;
  created_at: string;
  decided_at: string | null;
}

export interface MockWaMessage {
  id: string;
  organization_id: string;
  direction: "in" | "out";
  phone: string;
  body: string;
  status: string;
  outcome: string | null;
  provider_ref: string | null;
  request_code: string | null;
  created_at: string;
}

export interface MockApprovalRecord {
  id: string;
  organization_id: string;
  task_id: string;
  task_title: string;
  member_id: string;
  member_name: string;
  phone: string | null;
  decision: "approved" | "rejected" | "revise";
  code: string | null;
  version: number;
  channel: "whatsapp" | "web";
  message: string;
  shown: Record<string, unknown>;
  decided_at: string;
}

export interface MockDownload {
  id: string;
  organization_id: string;
  member_name: string;
  kind: "hasil" | "pengetahuan" | "aplikasi";
  file_name: string;
  task_id: string | null;
  created_at: string;
}

export interface MockWaState {
  numbers: MockWaNumber[];
  requests: MockWaRequest[];
  messages: MockWaMessage[];
  records: MockApprovalRecord[];
  downloads: MockDownload[];
  /** agent_id → aturan */
  role_rules: Record<string, { number_id: string | null; owner_gate: boolean }>;
  /** `${agent_id}:${member_id}` yang sudah menerima peringatan */
  acks: string[];
}

const ORG = "org-nusantara";

export const seedWa = (): MockWaState => ({
  numbers: [
    { id: "wa-demo", organization_id: ORG, member_id: "member-demo", phone: "6281234567890", label: "HP dinas", status: "verified", verified_at: "2026-12-01T08:00:00Z", code: null },
  ],
  requests: [
    {
      id: "war-1",
      organization_id: ORG,
      approval_id: "approval-demo-1",
      code: "K014",
      task_id: "task-demo-1",
      task_title: "Surat undangan rapat koordinasi",
      agent_name: "Rani",
      member_id: "member-demo",
      version: 2,
      status: "open",
      reminders: 0,
      created_at: "2026-12-02T01:10:00Z",
      decided_at: null,
    },
  ],
  messages: [
    {
      id: "wam-1",
      organization_id: ORG,
      direction: "out",
      phone: "6281234567890",
      body:
        "[MBUTI] Persetujuan K014\nPekerjaan: Surat undangan rapat koordinasi (versi 2)\nDari: Rani\nBoleh lanjut \"Teruskan\" ke Tegar?\nPeriksa dokumennya di aplikasi: http://localhost:3000/admin/persetujuan?id=approval-demo-1\nBalas pesan ini dengan kalimat Anda (setuju, minta revisi, atau tolak), atau tulis:\n#SETUJU-K014\n#REVISI-K014 <catatan>\n#TOLAK-K014 <alasan>",
      status: "sent",
      outcome: null,
      provider_ref: "mock-0001",
      request_code: "K014",
      created_at: "2026-12-02T01:10:05Z",
    },
    {
      id: "wam-2",
      organization_id: ORG,
      direction: "in",
      phone: "6281234567890",
      body: "Kenapa tempat rapatnya di aula, bukan di ruang rapat?",
      status: "received",
      outcome: "discuss",
      provider_ref: "mock-0002",
      request_code: "K014",
      created_at: "2026-12-02T01:15:00Z",
    },
    {
      id: "wam-3",
      organization_id: ORG,
      direction: "out",
      phone: "6281234567890",
      body: "*Rani:* Di arahan tugas tertulis pesertanya 40 orang, dan ruang rapat hanya muat 20. Bila ingin diganti, sampaikan saja, nanti dicatat sebagai revisi.",
      status: "sent",
      outcome: null,
      provider_ref: "mock-0003",
      request_code: "K014",
      created_at: "2026-12-02T01:15:04Z",
    },
  ],
  records: [
    {
      id: "rec-1",
      organization_id: ORG,
      task_id: "task-demo-0",
      task_title: "Rekap SPJ perjalanan dinas November",
      member_id: "member-demo",
      member_name: "Pengguna Demo",
      phone: "6281234567890",
      decision: "approved",
      code: "K009",
      version: 1,
      channel: "whatsapp",
      message: "#SETUJU-K009",
      shown: { code: "K009", version: 1, summary: "Boleh lanjut \"Periksa\" ke Pemeriksa SPJ?", link: "http://localhost:3000/admin/persetujuan?id=approval-demo-0" },
      decided_at: "2026-11-30T03:21:00Z",
    },
  ],
  downloads: [{ id: "dl-1", organization_id: ORG, member_name: "Pengguna Demo", kind: "hasil", file_name: "Surat-Undangan-Rapat.docx", task_id: "task-demo-1", created_at: "2026-12-01T09:00:00Z" }],
  role_rules: {},
  acks: [],
});

export const ensureWa = (db: MockDatabase): MockWaState => {
  if (!db.wa) db.wa = seedWa();
  return db.wa;
};

/** Normalisasi nomor: angka saja dengan kode negara 62. */
export const normalizePhone = (raw: string): string | null => {
  const text = raw.split("@")[0].trim();
  let digits = text.replace(/\D/g, "");
  if (text.startsWith("+") || digits.startsWith("00")) digits = digits.replace(/^00/, "");
  else if (digits.startsWith("0")) digits = `62${digits.slice(1)}`;
  return digits.length >= 8 && digits.length <= 15 ? digits : null;
};
