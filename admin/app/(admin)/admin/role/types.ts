import type { AvatarConfig } from "../../_components/agent/avatar-config";
import type { SearchHit, WebSource } from "../pengetahuan/types";
import type { RevisionStatus } from "./formation-types";
import type { Finding, TaskAttachment } from "../tugas/types";

export type AgentStatus = "draft" | "active" | "paused";
export type OutputFormat = "text" | "template" | "table" | "json";
export type KnowledgeScope = "own" | "unit" | "organization";
export type ModelProfile = "fast" | "balanced" | "thorough";
export type InputFieldType = "short_text" | "long_text" | "number" | "date" | "choice";

/** Isian yang diminta role saat diberi tugas. */
export interface InputField {
  key: string;
  label: string;
  type: InputFieldType;
  required: boolean;
  options?: string[];
}

export interface CreateInterface {
  name: string;
  title: string;
  unit_id: string | null;
  goal: string;
  status: AgentStatus;
  /**
   * Hanya saat membuat. `formation` (bawaan di layar) = bentuk dengan analisis, role mulai sebagai draf;
   * `manual` = isian langsung menjadi versi 1.
   */
  mode?: "formation" | "manual";
}

/** Mode penyusunan (E3c) */
export type ComposeMode = "data" | "complete" | "free";

export const COMPOSE_MODE_LABEL: Record<ComposeMode, { label: string; hint: string }> = {
  data: { label: "Dari data", hint: "Hanya memakai data yang ada; yang kurang ditulis sebagai isian kosong. Bawaan." },
  complete: { label: "Lengkapi", hint: "Narasi, analisis, dan saran yang kosong disusun role. Angka dan tanggal tidak dibuat." },
  free: { label: "Susun bebas", hint: "Dokumen utuh walau tanpa data; contoh angka boleh dibuat dan wajib disetujui manusia." },
};

/** Bagian yang disusun sendiri oleh role; ditampilkan di aplikasi, tidak tercetak di dokumen */
export interface ComposedItem {
  part: string;
  note: string;
}

export interface UpdateInterface extends CreateInterface {
  instructions: string;
  input_spec: InputField[];
  output_format: OutputFormat;
  output_template: string;
  acceptance_criteria: string[];
  knowledge_scope: KnowledgeScope;
  model_profile: ModelProfile;
  owner_member_id: string | null;
  avatar: AvatarConfig;
  /** Boleh mencari di internet (E1d); bawaan mati */
  web_search: boolean;
  /** Mode penyusunan bawaan role (E3c) */
  compose_mode: ComposeMode;
  /** Hasil diteruskan tanpa menunggu persetujuan */
  auto_approve: boolean;
}

export interface ResponseInterface extends UpdateInterface {
  id: string;
  /** Nomor versi Final yang dipakai bekerja; 0 bila belum pernah Final */
  active_version_no: number;
  /** Status revisi yang sedang disusun; null bila tidak ada */
  revision_status: RevisionStatus | null;
  unit_name: string | null;
  unit_color: string | null;
  owner_name: string | null;
  document_count: number;
  relation_count: number;
  task_count: number;
  created_at: string;
  updated_at: string;
}

export interface ResponseListInterface {
  success: boolean;
  statusCode: number;
  total: number;
  skip: number;
  limit: number;
  data: ResponseInterface[];
  summary: Record<AgentStatus, number>;
}

export interface TrialRequest {
  brief: string;
  inputs: Record<string, string>;
  /** Lampiran dari POST /tugas/lampiran (E1c) */
  attachment_ids?: string[];
}

export interface TrialResult {
  simulated: boolean;
  status: "done" | "need_info" | "not_in_documents";
  output: string;
  notes: string;
  /** Mode yang dipakai (mode role) dan bagian buatan role (E3c) */
  compose_mode: ComposeMode;
  composed: ComposedItem[];
  prompt_preview: string;
  missing_inputs: string[];
  /** Potongan dokumen yang dipakai sebagai dasar (kosong bila tidak ada) */
  citations: SearchHit[];
  /** Biaya dalam rupiah; 0 bila model tidak dipanggil */
  cost: number;
  /** Kosong bila model tidak dipanggil */
  model: string;
  /** Lampiran yang dibaca dan temuannya (E1c) */
  attachments: TaskAttachment[];
  findings: Finding[];
  /** Sumber internet (E1d) */
  web_sources: WebSource[];
}

export const STATUS_LABEL: Record<AgentStatus, string> = {
  draft: "Draf",
  active: "Aktif",
  paused: "Dijeda",
};

export const OUTPUT_FORMAT_LABEL: Record<OutputFormat, string> = {
  text: "Teks bebas",
  template: "Mengikuti templat",
  table: "Tabel",
  json: "Data terstruktur (JSON)",
};

export const KNOWLEDGE_SCOPE_LABEL: Record<KnowledgeScope, { label: string; hint: string }> = {
  own: { label: "Dokumen role ini", hint: "Paling ketat: dokumen role ini dan dokumen seluruh organisasi." },
  unit: { label: "Dokumen satu unit", hint: "Ditambah dokumen unit dan role lain di unit yang sama." },
  organization: { label: "Semua dokumen", hint: "Paling luas, termasuk milik unit dan role lain." },
};

export const MODEL_PROFILE_LABEL: Record<ModelProfile, { label: string; hint: string }> = {
  fast: { label: "Cepat", hint: "Hemat, untuk langkah ringan." },
  balanced: { label: "Seimbang", hint: "Bawaan untuk kerja sehari-hari." },
  thorough: { label: "Teliti", hint: "Untuk pemeriksa dan dokumen panjang." },
};

export const INPUT_TYPE_LABEL: Record<InputFieldType, string> = {
  short_text: "Teks singkat",
  long_text: "Teks panjang",
  number: "Angka",
  date: "Tanggal",
  choice: "Pilihan",
};
