/** Kerja di aplikasi luar: putaran, bukti, catatan, dan jalan pintas (kontrak API bagian 22). */
export type RunStatus = "queued" | "running" | "waiting_approval" | "waiting_otp" | "waiting_answer" | "succeeded" | "failed" | "stopped";

export interface NamedValue {
  label: string;
  value: string;
}

export interface RunEvent {
  no: number;
  step_no: number | null;
  message: string;
  status: "done" | "waiting" | "blocked" | "failed";
  screenshot_url: string | null;
  created_at: string;
}

/** Pilihan jawaban; nomornya sama dengan penanda pada tangkapan layar */
export interface RunChoice {
  no: number;
  label: string;
}

/**
 * `question`: role ragu dan bertanya. `button`: sebuah tombol mengirim data dan pemilik menentukan
 * fungsinya. `access`: akun brankas bercara akses "tanya dulu", role minta izin sebelum masuk.
 */
export interface RunPending {
  kind: "approval" | "access" | "otp" | "question" | "button";
  question: string;
  values: NamedValue[];
  /** Kosong selain untuk `question` dan `button` */
  choices: RunChoice[];
  screenshot_url: string | null;
  /** Batas waktu memasukkan kode OTP */
  expires_at: string | null;
}

/** Dari mana berkas diterima: unduhan, halaman di tab baru, atau dialog cetak */
export type AppFileSource = "download" | "new_tab" | "print";
/** Pencocokan nama dan nomor identitas di dalam berkas dengan permintaan */
export type AppFileCheck = "matched" | "mismatch" | "unchecked";

/** Berkas hasil dari aplikasi */
export interface AppFile {
  id: string;
  name: string;
  mime_type: string;
  size_bytes: number;
  source: AppFileSource;
  check: AppFileCheck;
  check_detail: string;
  /** Backend: path API yang perlu sesi; data contoh: data URL */
  url: string;
}

export interface RunDetail {
  id: string;
  status: RunStatus;
  /** Alasan berhenti atau keterangan hasil */
  message: string;
  /** Tugas pemilik putaran */
  task_id: string;
  app_name: string;
  role_id: string;
  role_name: string;
  created_by_name: string;
  created_at: string;
  finished_at: string | null;
  inputs: NamedValue[];
  events: RunEvent[];
  /** Data yang dibaca dari halaman */
  outputs: NamedValue[];
  pending: RunPending | null;
  /** Berkas yang diterima dari aplikasi; kosong bagi yang tidak boleh mengelola */
  files: AppFile[];
  can_decide: boolean;
}

export interface VaultAccountOption {
  id: string;
  name: string;
  locked: boolean;
}

/** Akun brankas role yang bisa dipakai untuk kerja di aplikasi */
export interface AppAccounts {
  accounts: VaultAccountOption[];
  /** Penanggung jawab role, pemilik, atau admin */
  can_manage: boolean;
}

/** `choice` null dengan `text` kosong berarti "bukan semuanya" */
export interface AnswerRequest {
  choice: number | null;
  text: string;
}

/** Cara memakai aplikasi yang diingat role; tidak memuat data dari aplikasi */
export interface AppNote {
  id: string;
  account_id: string;
  account_name: string;
  /** `how`: jawaban tentang cara pakai, bisa diubah. `button`: fungsi sebuah tombol, hanya bisa dihapus */
  kind: "how" | "button";
  text: string;
  answered_by_name: string;
  updated_at: string;
}

/** Jalan pintas dari kerja yang berhasil, diikuti lagi untuk perintah yang sama */
export interface AppPath {
  id: string;
  account_id: string;
  account_name: string;
  command: string;
  /** Keterangan tiap langkah */
  steps: string[];
  successful_runs: number;
  updated_at: string;
}

export const RUN_STATUS: Record<RunStatus, { label: string; variant: "success" | "warning" | "danger" | "info" | "neutral" }> = {
  queued: { label: "Antre", variant: "neutral" },
  running: { label: "Berjalan", variant: "info" },
  waiting_approval: { label: "Menunggu persetujuan", variant: "warning" },
  waiting_otp: { label: "Menunggu kode OTP", variant: "warning" },
  waiting_answer: { label: "Menunggu jawaban", variant: "warning" },
  succeeded: { label: "Berhasil", variant: "success" },
  failed: { label: "Gagal", variant: "danger" },
  stopped: { label: "Dihentikan", variant: "neutral" },
};

export const isActiveRun = (status: RunStatus) => ["queued", "running", "waiting_approval", "waiting_otp", "waiting_answer"].includes(status);
