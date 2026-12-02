import { isActiveRun, type AppAccounts, type AppNote, type RunDetail } from "@/app/(admin)/admin/kerja-aplikasi/types";
import { finishRun, logEvent, type MockAppNote, type MockBrowserRun } from "../browser";
import { answerLive, decideApproval } from "../engine";
import { isFailure, nowIso, requireMember, text } from "../context";
import { fail, ok, type MockContext, type MockResponse, type MockRoute } from "../router";
import type { MockMembership } from "../seed";

const ADMIN = "/api/v1/admin";
const NO_ACCESS = "Hanya penanggung jawab role, pemilik, atau admin yang dapat mengatur kerja di aplikasi.";

const nameOf = (ctx: MockContext, memberId: string | null) =>
  ctx.db.users.find((u) => u.id === ctx.db.memberships.find((m) => m.id === memberId)?.user_id)?.full_name ?? null;

const agentOf = (ctx: MockContext, self: MockMembership, id: string) =>
  ctx.db.agents.find((a) => a.id === id && a.organization_id === self.organization_id);

const canManage = (self: MockMembership, ownerId: string | null | undefined) =>
  ["owner", "admin"].includes(self.access_role) || (self.access_role !== "viewer" && ownerId === self.id);

const accountOf = (ctx: MockContext, id: string) => ctx.db.vault_accounts.find((a) => a.id === id) ?? null;

const lockedAccount = (ctx: MockContext, accountId: string) => {
  const account = accountOf(ctx, accountId);
  const agent = ctx.db.agents.find((a) => a.id === account?.agent_id);
  return !account || Boolean(account.login_failed) || account.responsible_member_id !== agent?.owner_member_id;
};

const toRun = (ctx: MockContext, self: MockMembership, run: MockBrowserRun): RunDetail => {
  const agent = ctx.db.agents.find((a) => a.id === run.agent_id)!;
  const sees = canManage(self, agent.owner_member_id);
  return {
    id: run.id,
    status: run.status,
    message: run.message,
    task_id: run.task_id,
    app_name: accountOf(ctx, run.account_id)?.name ?? "Aplikasi",
    role_id: agent.id,
    role_name: agent.name,
    created_by_name: nameOf(ctx, run.created_by_member_id) ?? "Sistem",
    created_at: run.created_at,
    finished_at: run.finished_at,
    inputs: sees ? run.inputs : [],
    events: sees ? run.events : run.events.map((e) => ({ ...e, screenshot_url: null })),
    outputs: sees ? run.outputs : [],
    pending: sees ? run.pending : null,
    files: sees ? (run.files ?? []) : [],
    can_decide: sees,
  };
};

const toNote = (ctx: MockContext, note: MockAppNote): AppNote => ({
  id: note.id,
  account_id: note.account_id,
  account_name: accountOf(ctx, note.account_id)?.name ?? "",
  kind: note.kind,
  text: note.text,
  answered_by_name: nameOf(ctx, note.member_id) ?? "",
  updated_at: note.updated_at,
});

const noteScope = (ctx: MockContext): { self: MockMembership; note: MockAppNote } | MockResponse => {
  const self = requireMember(ctx);
  if (isFailure(self)) return self;
  const note = ctx.db.app_notes.find((n) => n.id === ctx.params.id && n.organization_id === self.organization_id);
  const agent = note && agentOf(ctx, self, note.agent_id);
  if (!note || !agent) return fail(404, "Catatan tidak ditemukan.");
  if (!canManage(self, agent.owner_member_id)) return fail(403, NO_ACCESS);
  return { self, note };
};

type RunScope = { self: MockMembership; run: MockBrowserRun };

const runScope = (ctx: MockContext, manage: boolean): RunScope | MockResponse => {
  const self = requireMember(ctx);
  if (isFailure(self)) return self;
  const run = ctx.db.browser_runs.find((r) => r.id === ctx.params.run_id && r.organization_id === self.organization_id);
  const agent = run && agentOf(ctx, self, run.agent_id);
  if (!run || !agent) return fail(404, "Putaran tidak ditemukan.");
  if (manage && !canManage(self, agent.owner_member_id)) return fail(403, NO_ACCESS);
  return { self, run };
};

export const kerjaAplikasiRoutes: MockRoute[] = [
  {
    method: "GET",
    path: `${ADMIN}/role/:role_id/akun-aplikasi`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const agent = agentOf(ctx, self, ctx.params.role_id);
      if (!agent) return fail(404, "Role tidak ditemukan.");
      const accounts = ctx.db.vault_accounts.filter((a) => a.agent_id === agent.id).map((a) => ({ id: a.id, name: a.name, locked: lockedAccount(ctx, a.id) }));
      return ok<AppAccounts>({ accounts, can_manage: canManage(self, agent.owner_member_id) });
    },
  },
  {
    method: "GET",
    path: `${ADMIN}/kerja-aplikasi/:run_id`,
    handler: (ctx) => {
      const scope = runScope(ctx, false);
      if ("body" in scope) return scope;
      return ok(toRun(ctx, scope.self, scope.run));
    },
  },
  {
    method: "POST",
    path: `${ADMIN}/kerja-aplikasi/:run_id/putuskan`,
    handler: (ctx) => {
      const scope = runScope(ctx, true);
      if ("body" in scope) return scope;
      const { run } = scope;
      if (run.status !== "waiting_approval") return fail(409, "Putaran ini tidak sedang menunggu persetujuan.");
      const decision = (ctx.body as { decision?: string } | null)?.decision;
      if (decision !== "approved" && decision !== "rejected") return fail(422, "Keputusan tidak dikenal.");
      const approval = ctx.db.approvals.find((a) => a.status === "pending" && a.follow_up.type === "browser_run" && a.follow_up.run_id === run.id);
      if (!approval) return fail(409, "Putaran ini sudah tidak menunggu keputusan.");
      decideApproval(ctx.db, approval, decision, decision === "rejected" ? "Ditolak dari halaman putaran." : "", scope.self.id, Date.now());
      return ok(toRun(ctx, scope.self, run), decision === "approved" ? "Disetujui." : "Ditolak.");
    },
  },
  {
    method: "POST",
    path: `${ADMIN}/kerja-aplikasi/:run_id/jawab`,
    handler: (ctx) => {
      const scope = runScope(ctx, true);
      if ("body" in scope) return scope;
      const { run } = scope;
      const pending = run.pending;
      if (run.status !== "waiting_answer" || !pending) return fail(409, "Putaran ini tidak sedang menunggu jawaban.");
      const b = (ctx.body ?? {}) as { choice?: number | null; text?: string };
      const picked = pending.choices.find((c) => c.no === b.choice);
      const words = text(b.text, 500);
      if (b.choice != null && !picked) return fail(422, "Pilihan itu tidak ada.");
      if (pending.kind === "button" && !picked) return fail(422, "Pilih salah satu fungsi tombol.");
      if (!picked && !words && !pending.choices.length) return fail(422, "Tulis arahan Anda.");
      answerLive(ctx.db, run.id, picked?.label ?? (words || "Bukan semuanya"), scope.self.id, Date.now());
      return ok(toRun(ctx, scope.self, run), "Jawaban dikirim.");
    },
  },
  {
    method: "GET",
    path: `${ADMIN}/role/:role_id/catatan-aplikasi`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const agent = agentOf(ctx, self, ctx.params.role_id);
      if (!agent) return fail(404, "Role tidak ditemukan.");
      if (!canManage(self, agent.owner_member_id)) return fail(403, NO_ACCESS);
      const notes = ctx.db.app_notes.filter((n) => n.agent_id === agent.id).sort((a, b) => b.updated_at.localeCompare(a.updated_at));
      return ok(notes.map((n) => toNote(ctx, n)));
    },
  },
  {
    method: "GET",
    path: `${ADMIN}/role/:role_id/jalan-pintas`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const agent = agentOf(ctx, self, ctx.params.role_id);
      if (!agent) return fail(404, "Role tidak ditemukan.");
      if (!canManage(self, agent.owner_member_id)) return fail(403, NO_ACCESS);
      const paths = ctx.db.app_paths.filter((p) => p.agent_id === agent.id).sort((a, b) => b.updated_at.localeCompare(a.updated_at));
      return ok(paths.map((p) => ({ id: p.id, account_id: p.account_id, account_name: accountOf(ctx, p.account_id)?.name ?? "", command: p.command, steps: p.steps, successful_runs: p.successful_runs, updated_at: p.updated_at })));
    },
  },
  {
    method: "POST",
    path: `${ADMIN}/jalan-pintas/:id/hapus`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const path = ctx.db.app_paths.find((p) => p.id === ctx.params.id && p.organization_id === self.organization_id);
      const agent = path && agentOf(ctx, self, path.agent_id);
      if (!path || !agent) return fail(404, "Jalan pintas tidak ditemukan.");
      if (!canManage(self, agent.owner_member_id)) return fail(403, NO_ACCESS);
      ctx.db.app_paths = ctx.db.app_paths.filter((p) => p.id !== path.id);
      return ok(null, "Jalan pintas dihapus.");
    },
  },
  {
    method: "PUT",
    path: `${ADMIN}/catatan-aplikasi/:id`,
    handler: (ctx) => {
      const found = noteScope(ctx);
      if ("body" in found) return found;
      if (found.note.kind !== "how") return fail(409, "Fungsi tombol tidak bisa diubah; hapus agar ditanyakan lagi.");
      const words = text((ctx.body as { text?: string } | null)?.text, 1000);
      if (words.length < 5) return fail(422, "Isi catatan minimal 5 karakter.");
      Object.assign(found.note, { text: words, member_id: found.self.id, updated_at: nowIso() });
      return ok(toNote(ctx, found.note), "Catatan disimpan.");
    },
  },
  {
    method: "POST",
    path: `${ADMIN}/catatan-aplikasi/:id/hapus`,
    handler: (ctx) => {
      const found = noteScope(ctx);
      if ("body" in found) return found;
      ctx.db.app_notes = ctx.db.app_notes.filter((n) => n.id !== found.note.id);
      return ok(null, "Catatan dihapus.");
    },
  },
  {
    method: "POST",
    path: `${ADMIN}/kerja-aplikasi/:run_id/otp`,
    handler: (ctx) => {
      const scope = runScope(ctx, true);
      if ("body" in scope) return scope;
      const { run } = scope;
      if (run.status !== "waiting_otp") return fail(409, "Putaran ini tidak sedang menunggu kode.");
      const code = text((ctx.body as { code?: string } | null)?.code, 12);
      if (!/^[A-Za-z0-9]{4,12}$/.test(code)) return fail(422, "Kode OTP 4 sampai 12 huruf atau angka.");
      logEvent(run, "Kode OTP diterima.", "done", Date.now());
      Object.assign(run, { status: "queued", pending: null, needs_otp: false, ready_at: Date.now() + 800 });
      return ok(toRun(ctx, scope.self, run), "Kode dikirim.");
    },
  },
  {
    method: "POST",
    path: `${ADMIN}/kerja-aplikasi/:run_id/hentikan`,
    handler: (ctx) => {
      const scope = runScope(ctx, true);
      if ("body" in scope) return scope;
      const { run } = scope;
      if (!isActiveRun(run.status)) return fail(409, "Putaran sudah selesai.");
      logEvent(run, "Dihentikan pengguna.", "blocked", Date.now());
      finishRun(run, "stopped", "Dihentikan pengguna.", Date.now());
      return ok(toRun(ctx, scope.self, run), "Putaran dihentikan.");
    },
  },
];
