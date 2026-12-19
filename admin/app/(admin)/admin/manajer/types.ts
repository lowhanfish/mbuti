export interface ManagerNewRole {
  name: string;
  title: string;
  goal: string;
  instructions: string;
}

export interface ManagerStep {
  name: string;
  title: string;
  /** Kosong untuk role yang baru akan dibuat */
  agent_id: string | null;
  action: "work" | "review";
}

export interface ManagerRoutine {
  action: "create" | "change" | "pause" | "resume" | "cancel";
  /** Untuk tugas rutin baru terisi sesudah disetujui */
  schedule_id: string | null;
  rule_text: string;
  /** Sampai tiga putaran berikutnya */
  next: string[];
  /** Hal yang diasumsikan saat membaca jadwal */
  notes: string[];
  /** Arti persetujuan bagi izin akun aplikasi */
  permission: string;
}

export interface ManagerProposal {
  /** Usulan lama tidak punya tiga bidang pertama */
  kind?: "task" | "routine" | "choice" | "skill" | "merge";
  /** Hanya skill: kalimat yang perlu diperiksa */
  notes?: string[];
  routine?: ManagerRoutine | null;
  options?: { label: string; description: string }[];
  status: "pending" | "done" | "cancelled" | "failed";
  agent_id: string;
  agent_name: string;
  agent_title: string;
  title: string;
  brief: string;
  /** Akun aplikasi yang dipakai; kosong bila tugasnya tidak bekerja di aplikasi */
  app_name: string | null;
  inputs: { key: string; label: string; value: string }[];
  /** Bidang alur di bawah ini kosong untuk tugas satu role */
  flow_id: string | null;
  flow_name: string | null;
  description: string;
  final_approval: boolean;
  new_roles: ManagerNewRole[];
  steps: ManagerStep[];
  task_id: string | null;
  message: string;
}

export interface ManagerMessage {
  id: string;
  direction: "in" | "out";
  body: string;
  proposal: ManagerProposal | null;
  /** Hanya pada kabar tugas */
  link?: string | null;
  link_label?: string | null;
  created_at: string;
}

export interface Conversation {
  success: boolean;
  message: string;
  data: ManagerMessage[];
  /** Masih ada pesan yang lebih lama */
  has_more: boolean;
}

export interface SendMessageInterface {
  text: string;
}

export interface DecideProposalInterface {
  id: string;
  action: "setujui" | "batal";
}
