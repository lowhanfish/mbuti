/** Pemeriksaan pilihan alur pada tugas dan tugas rutin data contoh (E4c). */
import type { MockTask } from "./engine";
import { text } from "./context";
import type { MockDatabase, MockMembership } from "./seed";

export const readTaskFlow = (db: MockDatabase, self: MockMembership, agentId: string, flowId: unknown, values: unknown): MockTask["flow"] | string => {
  if (!flowId) return null;
  const flow = db.browser_flows.find((f) => f.id === flowId && f.agent_id === agentId);
  const agent = db.agents.find((a) => a.id === agentId);
  if (!flow) return "Alur yang dipilih tidak ada pada role ini.";
  const manager = ["owner", "admin"].includes(self.access_role) || (self.access_role !== "viewer" && agent?.owner_member_id === self.id);
  if (!manager) return "Hanya penanggung jawab role, pemilik, atau admin yang dapat memakai alur.";
  if (flow.status !== "approved") return "Alur belum disetujui.";
  const given = (values ?? {}) as Record<string, unknown>;
  return {
    flow_id: flow.id,
    name: flow.name,
    values: Object.fromEntries(flow.inputs.map((i) => [i.key, text(given[i.key], 2000)]).filter(([, v]) => v)),
  };
};

/** Akun untuk kerja langsung di aplikasi (E4d). */
export const readTaskApp = (db: MockDatabase, self: MockMembership, agentId: string, accountId: unknown, flowId: unknown): MockTask["app"] | string => {
  if (!accountId) return null;
  if (flowId) return "Pilih salah satu: kerja langsung di aplikasi atau alur tersimpan.";
  const agent = db.agents.find((a) => a.id === agentId);
  const manager = ["owner", "admin"].includes(self.access_role) || (self.access_role !== "viewer" && agent?.owner_member_id === self.id);
  if (!manager) return "Hanya penanggung jawab role, pemilik, atau admin yang dapat memakai akun aplikasi.";
  const account = db.vault_accounts.find((a) => a.id === accountId && a.agent_id === agentId);
  if (!account) return "Akun brankas itu tidak ada pada role ini.";
  if (account.login_failed || account.responsible_member_id !== agent?.owner_member_id) return "Akun brankas perlu dikonfirmasi penanggung jawab di tab Brankas.";
  return { account_id: account.id, account_name: account.name };
};
