export interface ManagerProposal {
  status: "pending" | "done" | "cancelled" | "failed";
  agent_id: string;
  agent_name: string;
  agent_title: string;
  title: string;
  brief: string;
  /** Akun aplikasi yang dipakai; kosong bila tugasnya tidak bekerja di aplikasi */
  app_name: string | null;
  inputs: { key: string; label: string; value: string }[];
  task_id: string | null;
  message: string;
}

export interface ManagerMessage {
  id: string;
  direction: "in" | "out";
  body: string;
  proposal: ManagerProposal | null;
  created_at: string;
}

export interface SendMessageInterface {
  text: string;
}

export interface DecideProposalInterface {
  id: string;
  action: "setujui" | "batal";
}
