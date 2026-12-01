/** Pemeriksaan pilihan akun aplikasi pada tugas dan tugas rutin data contoh. */
import type { MockTask } from "./engine";
import type { MockDatabase, MockMembership } from "./seed";

/** Akun untuk kerja langsung di aplikasi (E4d). */
export const readTaskApp = (db: MockDatabase, self: MockMembership, agentId: string, accountId: unknown): MockTask["app"] | string => {
  if (!accountId) return null;
  const agent = db.agents.find((a) => a.id === agentId);
  const manager = ["owner", "admin"].includes(self.access_role) || (self.access_role !== "viewer" && agent?.owner_member_id === self.id);
  if (!manager) return "Hanya penanggung jawab role, pemilik, atau admin yang dapat memakai akun aplikasi.";
  const account = db.vault_accounts.find((a) => a.id === accountId && a.agent_id === agentId);
  if (!account) return "Akun brankas itu tidak ada pada role ini.";
  if (account.login_failed || account.responsible_member_id !== agent?.owner_member_id) return "Akun brankas perlu dikonfirmasi penanggung jawab di tab Brankas.";
  return { account_id: account.id, account_name: account.name };
};
