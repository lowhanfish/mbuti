import type { ManagerMessage } from "@/app/(admin)/admin/manajer/types";
import { isFailure, newId, nowIso, requireMember, text } from "../context";
import { fail, ok, type MockContext, type MockRoute } from "../router";
import type { MockManagerMessage, MockMembership } from "../seed";
import { tugasRoutes } from "./tugas";

const BASE = "/api/v1/admin/manajer";

const conversation = (ctx: MockContext, self: MockMembership) =>
  ok<ManagerMessage[]>(
    ctx.db.manager_messages
      .filter((m) => m.member_id === self.id)
      .slice(-100)
      .map((m) => ({ id: m.id, direction: m.direction, body: m.body, proposal: m.proposal, created_at: m.created_at }))
  );

const push = (ctx: MockContext, self: MockMembership, direction: "in" | "out", body: string, proposal: MockManagerMessage["proposal"] = null) => {
  ctx.db.manager_messages.push({ id: newId("pesan"), member_id: self.id, direction, body, proposal, created_at: nowIso() });
};

const NO_FLOW = { flow_id: null, flow_name: null, description: "", final_approval: false, new_roles: [], steps: [] };

const NEW_ROLES = [
  { name: "Wulan", title: "Penyusun Surat", goal: "Menyusun surat dinas yang rapi.", instructions: "Ikuti tata naskah dinas." },
  { name: "Galih", title: "Pemeriksa Surat", goal: "Memeriksa surat sebelum dipakai.", instructions: "Periksa isi, bahasa, dan format." },
];

const letterPlan = (message: string): MockManagerMessage["proposal"] => ({
  status: "pending",
  agent_id: "",
  agent_name: "Wulan",
  agent_title: "Penyusun Surat",
  title: message.slice(0, 150),
  brief: message,
  app_name: null,
  inputs: [],
  flow_id: null,
  flow_name: "Surat undangan",
  description: "Surat undangan disusun lalu diperiksa.",
  final_approval: true,
  new_roles: NEW_ROLES,
  steps: [
    { name: "Wulan", title: "Penyusun Surat", agent_id: null, action: "work" },
    { name: "Galih", title: "Pemeriksa Surat", agent_id: null, action: "review" },
  ],
  task_id: null,
  message: "",
});

/** Role baru data contoh; relasi alurnya tidak disimulasikan. */
const createRoles = (ctx: MockContext, self: MockMembership) => {
  const template = ctx.db.agents.find((a) => a.organization_id === self.organization_id && a.status === "active") ?? ctx.db.agents[0];
  return NEW_ROLES.map((role) => {
    const found = ctx.db.agents.find((a) => a.organization_id === self.organization_id && a.name === role.name);
    if (found) return found.id;
    const agent = { ...structuredClone(template), ...role, id: newId("agent"), input_spec: [], owner_member_id: self.id };
    ctx.db.agents.push(agent);
    return agent.id;
  });
};

/** Tiruan pembacaan model: sapaan, pertanyaan, atau tugas. Backend memakai model sungguhan. */
const reply = (ctx: MockContext, self: MockMembership, message: string) => {
  const roles = ctx.db.agents.filter((a) => a.organization_id === self.organization_id && a.status === "active");
  if (/^(hai|halo|pagi|siang|sore|malam|terima ?kasih|makasih)\b/i.test(message)) return push(ctx, self, "out", "Halo. Ada yang bisa saya bantu?");
  if (message.endsWith("?")) {
    return push(ctx, self, "out", `Role aktif: ${roles.map((r) => `${r.name} (${r.title})`).join(", ") || "belum ada"}.`);
  }
  if (self.access_role === "viewer") return push(ctx, self, "out", "Pemantau tidak dapat memberi tugas. Minta pengelola mengubah hak akses Anda.");
  for (const old of ctx.db.manager_messages) {
    if (old.member_id === self.id && old.proposal?.status === "pending") old.proposal.status = "cancelled";
  }
  // Tiruan rencana dari kosong: pesan berisi "undangan" mengusulkan dua role baru dan alurnya
  if (/undangan/i.test(message)) return push(ctx, self, "out", "Saya usulkan alur surat undangan.", letterPlan(message));
  const agent = roles.find((r) => message.toLowerCase().includes(r.name.toLowerCase())) ?? roles[0];
  if (!agent) return push(ctx, self, "out", "Belum ada role aktif. Buat dulu di menu Role, lalu beri tugas lewat saya.");
  push(ctx, self, "out", `Saya usulkan dikerjakan ${agent.name}.`, {
    status: "pending",
    agent_id: agent.id,
    agent_name: agent.name,
    agent_title: agent.title,
    title: message.slice(0, 150),
    brief: message,
    app_name: null,
    // Tiruan: semua isian diisi dari pesannya; backend hanya mengisi yang benar-benar disebut
    inputs: agent.input_spec.map((f) => ({ key: f.key, label: f.label, value: message })),
    ...NO_FLOW,
    task_id: null,
    message: "",
  });
};

const pending = (ctx: MockContext, self: MockMembership) => {
  const found = ctx.db.manager_messages.find((m) => m.id === ctx.params.id && m.member_id === self.id);
  if (!found?.proposal) return fail(404, "Usulan tidak ditemukan.");
  if (found.proposal.status !== "pending") return fail(409, "Usulan ini sudah diputuskan.");
  return found.proposal;
};

export const manajerRoutes: MockRoute[] = [
  {
    method: "GET",
    path: `${BASE}/pesan`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      return isFailure(self) ? self : conversation(ctx, self);
    },
  },
  {
    method: "POST",
    path: `${BASE}/pesan`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const message = text((ctx.body as { text?: unknown } | null)?.text, 2000);
      if (!message) return fail(422, "Tulis pesannya dulu.");
      push(ctx, self, "in", message);
      reply(ctx, self, message);
      return conversation(ctx, self);
    },
  },
  {
    method: "POST",
    path: `${BASE}/usulan/:id/setujui`,
    handler: async (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const proposal = pending(ctx, self);
      if ("body" in proposal) return proposal;
      if (proposal.new_roles.length) proposal.agent_id = createRoles(ctx, self)[0];
      const create = tugasRoutes.find((r) => r.method === "POST" && r.path.endsWith("/tugas/create"))!;
      const created = await create.handler({
        ...ctx,
        body: { inputs: Object.fromEntries(proposal.inputs.map((i) => [i.key, i.value])), entry_agent_id: proposal.agent_id, title: proposal.title, brief: proposal.brief, budget_limit: ctx.db.settings[0].default_task_budget },
      });
      const result = created.body as { message: string; data?: { id: string } };
      if (created.status >= 300 || !result.data) {
        proposal.status = "failed";
        push(ctx, self, "out", `Tugas belum bisa dibuat: ${result.message} Buat lewat menu Tugas.`);
      } else {
        proposal.status = "done";
        proposal.task_id = result.data.id;
        push(ctx, self, "out", `Tugas dibuat untuk ${proposal.agent_name}: ${proposal.title}.`);
      }
      return conversation(ctx, self);
    },
  },
  {
    method: "POST",
    path: `${BASE}/usulan/:id/batal`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const proposal = pending(ctx, self);
      if ("body" in proposal) return proposal;
      proposal.status = "cancelled";
      push(ctx, self, "out", "Baik, dibatalkan. Tidak ada yang dibuat.");
      return conversation(ctx, self);
    },
  },
];
