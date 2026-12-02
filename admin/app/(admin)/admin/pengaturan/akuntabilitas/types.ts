/** Sama dengan `route.py` di backend `admin/akuntabilitas` (kontrak bagian 22). */

export interface RecordItem {
  id: string;
  task_id: string;
  task_title: string;
  member_name: string;
  phone: string | null;
  decision: "approved" | "rejected" | "revise";
  code: string | null;
  version: number;
  channel: "whatsapp" | "web";
  message: string;
  /** Yang ditampilkan kepada pemilik saat memutuskan */
  shown: Record<string, unknown>;
  decided_at: string;
}

export interface DownloadItem {
  id: string;
  member_name: string;
  kind: "hasil" | "pengetahuan" | "aplikasi";
  file_name: string;
  task_id: string | null;
  created_at: string;
}

export interface Responsibility {
  role_name: string;
  text: string;
  /** Hanya penanggung jawab role yang perlu menerimanya */
  required: boolean;
  accepted: boolean;
}

export const DECISION_LABEL: Record<RecordItem["decision"], string> = {
  approved: "Setuju",
  rejected: "Tolak",
  revise: "Minta revisi",
};

export const KIND_LABEL: Record<DownloadItem["kind"], string> = {
  hasil: "Hasil tugas",
  pengetahuan: "Pengetahuan",
  aplikasi: "Berkas dari aplikasi",
};
