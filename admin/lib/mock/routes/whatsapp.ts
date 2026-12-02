import { isFailure, newId, nowIso, requireManager, requireMember, text } from "../context";
import { fail, ok, type MockRoute } from "../router";
import { ensureWa, normalizePhone, type MockWaMessage, type MockWaNumber } from "../wa";

const BASE = "/api/v1/admin/whatsapp";
const AK = "/api/v1/admin/akuntabilitas";

const isManager = (role: string) => role === "owner" || role === "admin";

const memberName = (db: Parameters<typeof ensureWa>[0], memberId: string | null) => {
  const m = db.memberships.find((x) => x.id === memberId);
  return db.users.find((u) => u.id === m?.user_id)?.full_name ?? "";
};

const log = (db: Parameters<typeof ensureWa>[0], org: string, direction: "in" | "out", phone: string, body: string, extra: Partial<MockWaMessage> = {}) => {
  const wa = ensureWa(db);
  wa.messages.unshift({
    id: newId("wam"),
    organization_id: org,
    direction,
    phone,
    body,
    status: direction === "out" ? "sent" : "received",
    outcome: null,
    provider_ref: direction === "out" ? newId("mock") : null,
    request_code: null,
    created_at: nowIso(),
    ...extra,
  });
};

/** Pembacaan maksud yang disederhanakan: tagar jelas dikerjakan, yang lain ditanya ulang. */
const TAG = /#\s*(setuju|revisi|tolak)\s*[-_:]?\s*(k\d{3,})?\s*(.*)/i;

export const whatsappRoutes: MockRoute[] = [
  {
    method: "GET",
    path: BASE,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const wa = ensureWa(ctx.db);
      const manager = isManager(self.access_role);
      const numbers = wa.numbers
        .filter((n) => n.organization_id === self.organization_id && (manager || n.member_id === self.id))
        .map((n) => ({
          id: n.id,
          member_id: n.member_id,
          member_name: memberName(ctx.db, n.member_id),
          phone: n.phone,
          label: n.label,
          status: n.status,
          verified_at: n.verified_at,
          is_mine: n.member_id === self.id,
        }));
      const roles = ctx.db.agents
        .filter((a) => a.organization_id === self.organization_id)
        .map((a) => {
          const rule = wa.role_rules[a.id];
          const number = wa.numbers.find((n) => n.id === rule?.number_id);
          return {
            agent_id: a.id,
            agent_name: a.name,
            agent_title: a.title,
            owner_member_id: a.owner_member_id ?? null,
            owner_name: a.owner_member_id ? memberName(ctx.db, a.owner_member_id) : null,
            number_id: rule?.number_id ?? null,
            number_phone: number?.phone ?? null,
            owner_gate: rule?.owner_gate ?? false,
            can_edit: manager || a.owner_member_id === self.id,
          };
        });
      return ok({
        channel: "mock",
        simulator: true,
        numbers,
        roles,
        open_requests: wa.requests.filter((r) => r.organization_id === self.organization_id && r.status === "open").length,
      });
    },
  },
  {
    method: "POST",
    path: `${BASE}/nomor`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      if (self.access_role === "viewer") return fail(403, "Pemantau tidak bisa memakai persetujuan.");
      const body = (ctx.body ?? {}) as Record<string, unknown>;
      const phone = normalizePhone(text(body.phone, 24));
      if (!phone) return fail(422, "Nomor tidak valid. Tulis dengan kode negara, mis. 6281234567890.");
      const wa = ensureWa(ctx.db);
      if (wa.numbers.some((n) => n.phone === phone && n.status === "verified")) return fail(409, "Nomor ini sudah terverifikasi atas nama anggota lain.");
      let number = wa.numbers.find((n) => n.phone === phone && n.member_id === self.id);
      if (!number) {
        number = { id: newId("wa"), organization_id: self.organization_id, member_id: self.id, phone, label: text(body.label, 60), status: "pending", verified_at: null, code: null };
        wa.numbers.push(number);
      }
      number.code = String(Math.floor(100000 + Math.random() * 900000));
      log(ctx.db, self.organization_id, "out", phone, `[MBUTI] Kode verifikasi nomor WhatsApp: ${number.code}. Berlaku 10 menit. Jangan dibagikan kepada siapa pun.`);
      return ok({ id: number.id, member_id: self.id, member_name: memberName(ctx.db, self.id), phone, label: number.label, status: number.status, verified_at: null, is_mine: true }, "Kode verifikasi dikirim ke nomor itu.", 201);
    },
  },
  {
    method: "POST",
    path: `${BASE}/nomor/:id/verifikasi`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const number = ensureWa(ctx.db).numbers.find((n) => n.id === ctx.params.id && n.member_id === self.id);
      if (!number) return fail(404, "Nomor tidak ditemukan.");
      const code = text((ctx.body as Record<string, unknown>)?.code, 8);
      if (!number.code || code !== number.code) return fail(422, "Kode salah.");
      number.status = "verified";
      number.verified_at = nowIso();
      number.code = null;
      return ok({ id: number.id, member_id: self.id, member_name: memberName(ctx.db, self.id), phone: number.phone, label: number.label, status: "verified", verified_at: number.verified_at, is_mine: true }, "Nomor terverifikasi.");
    },
  },
  {
    method: "POST",
    path: `${BASE}/nomor/:id/kirim-ulang`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const number = ensureWa(ctx.db).numbers.find((n) => n.id === ctx.params.id && n.member_id === self.id);
      if (!number) return fail(404, "Nomor tidak ditemukan.");
      if (number.status === "verified") return fail(409, "Nomor ini sudah terverifikasi.");
      number.code = String(Math.floor(100000 + Math.random() * 900000));
      log(ctx.db, self.organization_id, "out", number.phone, `[MBUTI] Kode verifikasi nomor WhatsApp: ${number.code}. Berlaku 10 menit. Jangan dibagikan kepada siapa pun.`);
      return ok(null, "Kode baru dikirim.");
    },
  },
  {
    method: "DELETE",
    path: `${BASE}/nomor/:id`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const wa = ensureWa(ctx.db);
      const number = wa.numbers.find((n) => n.id === ctx.params.id && n.organization_id === self.organization_id);
      if (!number) return fail(404, "Nomor tidak ditemukan.");
      if (number.member_id !== self.id) return fail(403, "Nomor ini milik anggota lain.");
      wa.numbers = wa.numbers.filter((n) => n.id !== number.id);
      for (const rule of Object.values(wa.role_rules)) if (rule.number_id === number.id) rule.number_id = null;
      return ok(null, "Nomor dihapus.");
    },
  },
  {
    method: "PUT",
    path: `${BASE}/role/:id`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const agent = ctx.db.agents.find((a) => a.id === ctx.params.id && a.organization_id === self.organization_id);
      if (!agent) return fail(404, "Role tidak ditemukan.");
      if (!isManager(self.access_role) && agent.owner_member_id !== self.id) return fail(403, "Hanya penanggung jawab role atau admin yang bisa mengubahnya.");
      const body = (ctx.body ?? {}) as Record<string, unknown>;
      const wa = ensureWa(ctx.db);
      const numberId = typeof body.number_id === "string" && body.number_id ? body.number_id : null;
      if (numberId) {
        const number: MockWaNumber | undefined = wa.numbers.find((n) => n.id === numberId);
        if (!number) return fail(404, "Nomor tidak ditemukan.");
        if (number.status !== "verified") return fail(422, "Nomor belum diverifikasi.");
        if (agent.owner_member_id && number.member_id !== agent.owner_member_id) return fail(422, "Nomor harus milik penanggung jawab role.");
      }
      wa.role_rules[agent.id] = { number_id: numberId, owner_gate: body.owner_gate === true };
      return ok(null, "Aturan WhatsApp role tersimpan.");
    },
  },
  {
    method: "GET",
    path: `${BASE}/permintaan`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const status = ctx.query.get("status") ?? "open";
      const data = ensureWa(ctx.db)
        .requests.filter((r) => r.organization_id === self.organization_id && (status === "all" || r.status === status) && (isManager(self.access_role) || r.member_id === self.id))
        .map((r) => ({ ...r, member_name: memberName(ctx.db, r.member_id), organization_id: undefined, member_id: undefined }));
      return ok(data);
    },
  },
  {
    method: "GET",
    path: `${BASE}/pesan`,
    handler: (ctx) => {
      const self = requireManager(ctx);
      if (isFailure(self)) return self;
      return ok(ensureWa(ctx.db).messages.filter((m) => m.organization_id === self.organization_id).slice(0, 100));
    },
  },
  {
    method: "POST",
    path: `${BASE}/tiruan/masuk`,
    handler: (ctx) => {
      const self = requireManager(ctx);
      if (isFailure(self)) return self;
      const body = (ctx.body ?? {}) as Record<string, unknown>;
      const phone = normalizePhone(text(body.phone, 24));
      const message = text(body.text, 2000);
      if (!phone || !message) return fail(422, "Nomor dan isi pesan wajib diisi.");
      const wa = ensureWa(ctx.db);
      const org = self.organization_id;
      const number = wa.numbers.find((n) => n.phone === phone && n.status === "verified");
      if (!number) {
        // Nomor asing tidak dijawab
        log(ctx.db, org, "in", phone, message, { outcome: "unverified" });
        return ok({ reply: null, handled: false });
      }
      const open = wa.requests.filter((r) => r.member_id === number.member_id && r.status === "open");
      const answer = (reply: string, outcome: string) => {
        log(ctx.db, org, "in", phone, message, { outcome });
        log(ctx.db, org, "out", phone, reply);
        return ok({ reply, handled: true });
      };
      const tag = TAG.exec(message);
      const code = (tag?.[2] ?? /\b(k\d{3,})\b/i.exec(message)?.[1] ?? "").toUpperCase();
      const replied = body.reply_to_ref ? wa.messages.find((m) => m.provider_ref === body.reply_to_ref && m.request_code) : undefined;
      const target = open.find((r) => r.code === (code || replied?.request_code));
      if (!tag || !target) {
        const list = open.map((r, i) => `${i + 1}. ${r.code}: "${r.task_title}" (versi ${r.version})`).join("\n");
        return answer(
          open.length
            ? `Pekerjaan mana yang Anda maksud atau apa keputusannya? Ada ${open.length} yang menunggu:\n${list}\nTulis dengan kodenya, mis. #SETUJU-${open[0].code}. Pekerjaan ditahan dan tidak diteruskan.`
            : "Tidak ada pekerjaan yang menunggu persetujuan Anda saat ini.",
          "clarify"
        );
      }
      const verb = tag[1].toLowerCase();
      const note = tag[3].trim();
      if (verb !== "setuju" && note.length < 5) return answer(`Mohon sertakan catatannya (minimal 5 karakter) untuk ${target.code}, mis. #${verb.toUpperCase()}-${target.code} <catatan Anda>`, "clarify");
      target.status = "decided";
      target.decided_at = nowIso();
      const decision = verb === "setuju" ? "approved" : verb === "tolak" ? "rejected" : "revise";
      wa.records.unshift({
        id: newId("rec"),
        organization_id: org,
        task_id: target.task_id,
        task_title: target.task_title,
        member_id: number.member_id,
        member_name: memberName(ctx.db, number.member_id),
        phone,
        decision,
        code: target.code,
        version: target.version,
        channel: "whatsapp",
        message,
        shown: { code: target.code, version: target.version, task: target.task_title },
        decided_at: nowIso(),
      });
      const label = { approved: "menyetujui", rejected: "menolak", revise: "meminta revisi" }[decision];
      return answer(`Dicatat: Anda ${label} ${target.code}: "${target.task_title}" (versi ${target.version}).`, "decision");
    },
  },
  {
    method: "GET",
    path: `${AK}/persetujuan`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const data = ensureWa(ctx.db)
        .records.filter((r) => r.organization_id === self.organization_id && (isManager(self.access_role) || r.member_id === self.id))
        .map(({ organization_id: _o, member_id: _m, ...rest }) => {
          void _o;
          void _m;
          return rest;
        });
      return ok(data);
    },
  },
  {
    method: "GET",
    path: `${AK}/unduhan`,
    handler: (ctx) => {
      const self = requireManager(ctx);
      if (isFailure(self)) return self;
      return ok(ensureWa(ctx.db).downloads.filter((d) => d.organization_id === self.organization_id).map(({ organization_id: _o, ...rest }) => {
        void _o;
        return rest;
      }));
    },
  },
  {
    method: "GET",
    path: `${AK}/role/:id/tanggung-jawab`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const agent = ctx.db.agents.find((a) => a.id === ctx.params.id && a.organization_id === self.organization_id);
      if (!agent) return fail(404, "Role tidak ditemukan.");
      return ok(responsibility(ctx.db, agent.id, agent.name, agent.owner_member_id === self.id, self.id));
    },
  },
  {
    method: "POST",
    path: `${AK}/role/:id/tanggung-jawab`,
    handler: (ctx) => {
      const self = requireMember(ctx);
      if (isFailure(self)) return self;
      const agent = ctx.db.agents.find((a) => a.id === ctx.params.id && a.organization_id === self.organization_id);
      if (!agent) return fail(404, "Role tidak ditemukan.");
      const wa = ensureWa(ctx.db);
      const key = `${agent.id}:${self.id}`;
      if (!wa.acks.includes(key)) wa.acks.push(key);
      return ok(responsibility(ctx.db, agent.id, agent.name, agent.owner_member_id === self.id, self.id), "Tercatat.");
    },
  },
];

const responsibility = (db: Parameters<typeof ensureWa>[0], agentId: string, name: string, required: boolean, memberId: string) => ({
  role_name: name,
  text: `Anda penanggung jawab role ${name}. Hasil kerja role ini menjadi tanggung jawab Anda: periksa isi dan risikonya sebelum menyetujui, karena risikonya ditanggung penanggung jawab role. Setiap persetujuan Anda, di aplikasi maupun lewat WhatsApp, dicatat beserta apa yang Anda lihat. Keamanan akun Anda, dan penyebaran data di luar sistem (misalnya berkas yang diunduh lalu dibagikan), juga menjadi tanggung jawab Anda sebagai pemegang akun. Setiap pengunduhan berkas dicatat.`,
  required,
  accepted: ensureWa(db).acks.includes(`${agentId}:${memberId}`),
});
