/** Simulasi alur aplikasi luar (E4b): belajar dan putaran berjalan bertahap seiring waktu. */
import type { AppFile, FlowInput, FlowStatus, FlowStep, NamedValue, RunEvent, RunMode, RunPending, RunStatus } from "@/app/(admin)/admin/alur/types";
import { newId } from "./context";
import type { MockDatabase } from "./seed";

export interface MockFlow {
  id: string;
  organization_id: string;
  agent_id: string;
  account_id: string;
  name: string;
  goal: string;
  status: FlowStatus;
  version: number;
  inputs: FlowInput[];
  steps: FlowStep[];
  note: string;
  trusted_submit: boolean;
  successful_runs: number;
  approved_at: string | null;
  approved_by_member_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface MockGate {
  at: number;
  kind: "question" | "button" | "approval";
}

export interface MockAppPath {
  id: string;
  organization_id: string;
  agent_id: string;
  account_id: string;
  command: string;
  steps: string[];
  successful_runs: number;
  updated_at: string;
}

export interface MockAppNote {
  id: string;
  organization_id: string;
  agent_id: string;
  account_id: string;
  kind: "how" | "button";
  text: string;
  member_id: string;
  updated_at: string;
}

export interface MockBrowserRun {
  id: string;
  organization_id: string;
  /** null untuk kerja langsung (E4d) */
  flow_id: string | null;
  /** Hanya kerja langsung: role, akun, langkah tugas, dan jawaban akhirnya */
  agent_id?: string;
  account_id?: string;
  step_id?: string;
  answer?: string;
  /** Titik berhenti kerja langsung, urut menurut langkah (E4e) */
  gates?: MockGate[];
  /** Berkas yang diterima dari aplikasi (E4f) */
  files?: AppFile[];
  mode: RunMode;
  status: RunStatus;
  message: string;
  flow_version: number;
  created_by_member_id: string;
  created_at: string;
  finished_at: string | null;
  inputs: NamedValue[];
  events: RunEvent[];
  outputs: NamedValue[];
  pending: RunPending | null;
  /** Langkah yang akan dikerjakan berikutnya */
  plan: FlowStep[];
  cursor: number;
  ready_at: number;
  /** Persetujuan atau OTP untuk langkah saat ini sudah diberikan */
  cleared: boolean;
  needs_otp: boolean;
  /** Putaran milik tugas (E4c) */
  task_id?: string | null;
  /** Hasil tugas berisi buatan role: tetap minta persetujuan walau alurnya dibebaskan */
  force_approval?: boolean;
}

const STEP_MS = 1500;
const iso = (ms: number) => new Date(ms).toISOString();
const escapeXml = (value: string) => value.replace(/[<>&"]/g, (c) => `&#${c.charCodeAt(0)};`);

/** Gambar pengganti tangkapan layar. */
export const mockShot = (title: string, line: string) =>
  `data:image/svg+xml;charset=utf-8,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" font-family="sans-serif"><rect width="640" height="400" fill="#f6f5fb"/><rect width="640" height="56" fill="#4c1d95"/><text x="24" y="36" fill="#fff" font-size="20">${escapeXml(title.slice(0, 50))}</text><rect x="40" y="96" width="560" height="260" rx="12" fill="#fff" stroke="#ddd6fe"/><text x="64" y="140" fill="#1f2937" font-size="18">${escapeXml(line.slice(0, 58))}</text><text x="64" y="330" fill="#9ca3af" font-size="14">Tangkapan layar data contoh</text></svg>`
  )}`;

export const planSteps = (accountName: string, url: string, goal: string, inputs: FlowInput[], hasTotp: boolean): FlowStep[] => {
  const raw: Array<Omit<FlowStep, "no" | "screenshot_url">> = [
    { action: "open", description: `Buka ${url}`, value_label: "", risk: "none" },
    { action: "login", description: "Isi kolom Username", value_label: "Username (brankas)", risk: "none" },
    { action: "login", description: "Isi kolom Password", value_label: "Password (brankas)", risk: "none" },
    { action: "click", description: "Tekan tombol Masuk", value_label: "", risk: "none" },
    ...(hasTotp ? [{ action: "login" as const, description: "Isi kode authenticator", value_label: "Kode authenticator (brankas)", risk: "none" as const }] : []),
    { action: "click", description: "Buka menu yang sesuai tujuan", value_label: "", risk: "none" },
    ...inputs.map((i) => ({ action: "fill" as const, description: `Isi kolom ${i.label}`, value_label: `Isian: ${i.label}`, risk: "none" as const })),
    /hapus/i.test(goal)
      ? { action: "click" as const, description: "Tekan tombol Hapus", value_label: "", risk: "delete" as const }
      : { action: "click" as const, description: "Tekan tombol Kirim", value_label: "", risk: "submit" as const },
  ];
  return raw.map((step, i) => ({ ...step, no: i + 1, screenshot_url: mockShot(accountName, `${i + 1}. ${step.description}`) }));
};

export const startRun = (
  db: MockDatabase,
  flow: MockFlow,
  mode: RunMode,
  memberId: string,
  plan: FlowStep[],
  inputs: NamedValue[]
): MockBrowserRun => {
  const now = Date.now();
  const run: MockBrowserRun = {
    id: newId("jalan"),
    organization_id: flow.organization_id,
    flow_id: flow.id,
    mode,
    status: "queued",
    message: "",
    flow_version: flow.version,
    created_by_member_id: memberId,
    created_at: iso(now),
    finished_at: null,
    inputs,
    events: [],
    outputs: [],
    pending: null,
    plan,
    cursor: 0,
    ready_at: now + STEP_MS,
    cleared: false,
    needs_otp: mode === "replay" && /otp/i.test(flow.goal),
  };
  db.browser_runs.push(run);
  return run;
};

export const logEvent = (run: MockBrowserRun, message: string, status: RunEvent["status"], at: number, step?: FlowStep) => {
  run.events.push({
    no: run.events.length + 1,
    step_no: step?.no ?? null,
    message,
    status,
    screenshot_url: step?.screenshot_url ?? null,
    created_at: iso(at),
  });
};

export const finishRun = (run: MockBrowserRun, status: RunStatus, message: string, at: number) => {
  run.status = status;
  run.message = message;
  run.pending = null;
  run.finished_at = iso(at);
};

const advance = (db: MockDatabase, run: MockBrowserRun, flow: MockFlow, at: number) => {
  run.status = "running";
  const step = run.plan[run.cursor];
  if (!step) {
    if (run.mode === "replay") {
      flow.successful_runs += 1;
      run.outputs = [{ label: "Nomor bukti", value: `LH-2026-${String(flow.successful_runs).padStart(3, "0")}` }];
      finishRun(run, "succeeded", "Selesai. Bukti tersimpan.", at);
    } else {
      flow.steps = run.plan;
      flow.status = "review";
      flow.note = "";
      finishRun(run, "succeeded", "Alur tersusun. Periksa langkahnya lalu setujui.", at);
    }
    flow.updated_at = iso(at);
    return;
  }
  if (run.mode === "replay" && step.action === "fill" && run.inputs.some((i) => /ubah tampilan/i.test(i.value))) {
    const reason = `Langkah ${step.no} (${step.description}) tidak ditemukan. Tampilan aplikasi kemungkinan berubah.`;
    logEvent(run, reason, "failed", at, step);
    finishRun(run, "needs_repair", reason, at);
    // Seperti backend: satu percobaan perbaikan otomatis, lalu menunggu diperiksa
    Object.assign(flow, { status: "learning", note: reason, version: flow.version + 1, trusted_submit: false, successful_runs: 0, approved_at: null, approved_by_member_id: null });
    startRun(db, flow, "repair", "", run.plan, flow.inputs.map((i) => ({ label: i.label, value: i.sample })));
    return;
  }
  if (run.needs_otp && step.action === "click" && step.no > 4 && !run.cleared) {
    run.status = "waiting_otp";
    run.pending = {
      kind: "otp",
      question: "Aplikasi meminta kode OTP yang dikirim ke ponsel atau email Anda.",
      values: [],
      choices: [],
      screenshot_url: mockShot("Verifikasi OTP", "Masukkan kode yang Anda terima"),
      expires_at: iso(at + 5 * 60_000),
    };
    logEvent(run, "Menunggu kode OTP dari pemilik.", "waiting", at, step);
    return;
  }
  if (step.risk !== "none") {
    if (run.mode !== "replay") {
      logEvent(run, `${step.description}: tidak ditekan saat belajar.`, "blocked", at, step);
      run.cursor += 1;
      run.ready_at = at + STEP_MS;
      return;
    }
    if (!run.cleared && !(step.risk === "submit" && flow.trusted_submit && !run.force_approval)) {
      run.status = "waiting_approval";
      run.pending = {
        kind: "approval",
        question: step.risk === "delete" ? `Program akan menekan "${step.description}". Data yang dihapus mungkin tidak bisa dikembalikan.` : "Isian sudah lengkap. Kirim ke aplikasi?",
        values: run.inputs,
        choices: [],
        screenshot_url: step.screenshot_url,
        expires_at: null,
      };
      logEvent(run, "Menunggu persetujuan sebelum mengirim.", "waiting", at, step);
      return;
    }
  }
  logEvent(run, step.description, "done", at, step);
  run.cursor += 1;
  run.cleared = false;
  run.ready_at = at + STEP_MS;
};

/** Kerja langsung (E4d): role membuka aplikasi dari arahan tugas, hanya membaca. */
export const startLiveRun = (
  db: MockDatabase,
  fields: { organization_id: string; agent_id: string; account_id: string; task_id: string; step_id: string; member_id: string },
  command: string,
  at: number
): MockBrowserRun => {
  const account = db.vault_accounts.find((a) => a.id === fields.account_id);
  const name = account?.name ?? "Aplikasi";
  const writes = /\b(kirim|simpan|hapus|ubah|setujui|tolak|unggah)/i.test(command);
  // Contoh keadaan yang membuat role berhenti: data mirip, tombol belum dikenal, dan perubahan data
  const knowsButton = db.app_notes.some((n) => n.account_id === fields.account_id && n.kind === "button");
  const gates: MockGate[] = [];
  if (/\barsip\b/i.test(command) && !knowsButton) gates.push({ at: 7, kind: "button" });
  if (/\b(ragu|andi)\b/i.test(command)) gates.push({ at: 8, kind: "question" });
  const raw: Array<[FlowStep["action"], string]> = [
    ["open", `Buka ${account?.url ?? name}`],
    ["login", "Isi kolom Username"],
    ["login", "Isi kolom Password"],
    ["click", "Tekan tombol Masuk"],
    ["click", "Buka menu yang sesuai arahan"],
    ["fill", "Isi kolom Pencarian"],
    ["click", "Tekan tombol Cari"],
    ["read", "Baca hasil pencarian"],
  ];
  if (writes) {
    raw.push(["click", "Tekan tombol Simpan"]);
    gates.push({ at: raw.length, kind: "approval" });
  }
  const run: MockBrowserRun = {
    id: newId("jalan"),
    organization_id: fields.organization_id,
    flow_id: null,
    agent_id: fields.agent_id,
    account_id: fields.account_id,
    step_id: fields.step_id,
    task_id: fields.task_id,
    mode: "live",
    status: "queued",
    message: "",
    flow_version: 0,
    created_by_member_id: fields.member_id,
    created_at: iso(at),
    finished_at: null,
    inputs: [{ label: "Perintah", value: command }],
    events: [],
    outputs: [],
    pending: null,
    plan: raw.map(([action, description], i) => ({ no: i + 1, action, description, value_label: "", risk: "none", screenshot_url: mockShot(name, `${i + 1}. ${description}`) })),
    cursor: 0,
    ready_at: at + STEP_MS,
    cleared: false,
    needs_otp: /otp/i.test(command),
    gates,
    files: [],
    answer: writes
      ? "Data sudah ditemukan dan perubahan yang Anda setujui sudah dikirim. Rinciannya ada pada bagian yang dibaca dari aplikasi."
      : "Data yang diminta sudah ditemukan. Rinciannya ada pada bagian yang dibaca dari aplikasi.",
  };
  if (db.app_paths.some((p) => p.account_id === fields.account_id && p.command === command)) {
    logEvent(run, "Mengikuti jalan pintas tersimpan.", "done", at);
  }
  db.browser_runs.push(run);
  return run;
};

/** Berkas contoh; kata "salah" pada perintah meniru berkas milik orang lain */
const mockFile = (runId: string, wrong: boolean): AppFile => {
  const body = `Profil pegawai (data contoh fiktif)\nNama: ${wrong ? "Pegawai Lain" : "Pegawai Contoh"}\nUnit: Bagian Umum\n`;
  return {
    id: `${runId}-berkas`,
    name: "profil-pegawai-contoh.txt",
    mime_type: "text/plain",
    size_bytes: body.length,
    source: "print",
    check: wrong ? "mismatch" : "matched",
    check_detail: wrong ? "Nama yang diminta tidak ada di dalam berkas." : "Nama yang diminta ada di dalam berkas.",
    url: `data:text/plain;charset=utf-8,${encodeURIComponent(body)}`,
  };
};

const advanceLive = (run: MockBrowserRun, at: number) => {
  run.status = "running";
  const step = run.plan[run.cursor];
  if (!step) {
    run.outputs = [{ label: "Hasil pencarian", value: "Contoh data (fiktif)\nNama: Pegawai Contoh\nUnit: Bagian Umum\nStatus: Aktif" }];
    const command = run.inputs[0]?.value ?? "";
    if (/\b(cetak|unduh)/i.test(command)) run.files = [mockFile(run.id, /salah/i.test(command))];
    finishRun(run, "succeeded", "Selesai dikerjakan di aplikasi.", at);
    return;
  }
  if (run.needs_otp && step.no === 5) {
    run.status = "waiting_otp";
    run.pending = {
      kind: "otp",
      question: "Aplikasi meminta kode OTP yang dikirim ke ponsel atau email Anda.",
      values: [],
      choices: [],
      screenshot_url: mockShot("Verifikasi OTP", "Masukkan kode yang Anda terima"),
      expires_at: iso(at + 5 * 60_000),
    };
    logEvent(run, "Menunggu kode OTP dari pemilik.", "waiting", at, step);
    return;
  }
  const gate = run.gates?.[0];
  if (gate && gate.at === step.no) {
    pauseLive(run, gate.kind, step, at);
    return;
  }
  logEvent(run, step.description, "done", at, step);
  run.cursor += 1;
  run.ready_at = at + STEP_MS;
};

const pauseLive = (run: MockBrowserRun, kind: MockGate["kind"], step: FlowStep, at: number) => {
  const shot = mockShot("Menunggu pemilik", step.description);
  const base = { values: [], choices: [], screenshot_url: shot, expires_at: null };
  if (kind === "approval") {
    run.status = "waiting_approval";
    run.pending = {
      ...base,
      kind,
      question: 'Role akan menekan "Simpan" untuk mengubah data di aplikasi. Setujui?',
      values: [{ label: "Pencarian", value: "Pegawai Contoh" }],
    };
  } else if (kind === "button") {
    run.status = "waiting_answer";
    run.pending = {
      ...base,
      kind,
      question: 'Tombol "Cari" mengirim data ke aplikasi. Apa fungsinya?',
      choices: [
        { no: 1, label: "Hanya pencarian atau cetak (tidak mengubah data)" },
        { no: 2, label: "Mengubah data: minta persetujuan" },
        { no: 3, label: "Jangan ditekan" },
      ],
    };
  } else {
    run.status = "waiting_answer";
    run.pending = {
      ...base,
      kind,
      question: "Ada dua pegawai yang cocok. Yang mana yang dimaksud?",
      choices: [
        { no: 1, label: "Andi Contoh · 10001 · Bagian Umum" },
        { no: 2, label: "Andi Contohan · 10002 · Bagian Keuangan" },
      ],
    };
  }
  logEvent(run, kind === "approval" ? "Menunggu persetujuan sebelum menekan tombol." : "Menunggu jawaban pemilik.", "waiting", at, step);
};

/** Lanjutkan kerja langsung sesudah dijawab atau disetujui */
export const resumeLive = (run: MockBrowserRun, message: string, at: number) => {
  logEvent(run, message, "done", at);
  const gate = run.gates?.shift();
  // Tombol yang sudah diputuskan ditekan pada langkah itu
  Object.assign(run, { status: "queued", pending: null, cleared: Boolean(gate), ready_at: at + 800 });
};

/** Simpan atau perbarui jalan pintas sesudah berhasil; jawaban tentang data tidak dijadikan jalan */
const savePath = (db: MockDatabase, run: MockBrowserRun, at: number) => {
  const command = run.inputs[0]?.value ?? "";
  if (/\b(ragu|andi)\b/i.test(command)) return;
  const found = db.app_paths.find((p) => p.account_id === run.account_id && p.command === command);
  if (found) {
    Object.assign(found, { successful_runs: found.successful_runs + 1, updated_at: iso(at) });
    return;
  }
  db.app_paths.push({
    id: newId("pintas"),
    organization_id: run.organization_id,
    agent_id: run.agent_id!,
    account_id: run.account_id!,
    command,
    steps: run.plan.map((s) => s.description),
    successful_runs: 1,
    updated_at: iso(at),
  });
};

/** Majukan semua putaran aktif sampai waktu `now`. Mengembalikan true bila ada yang berubah. */
export const advanceRuns = (db: MockDatabase, now: number) => {
  let changed = false;
  for (const run of db.browser_runs) {
    const flow = db.browser_flows.find((f) => f.id === run.flow_id);
    if (!flow && run.mode !== "live") continue;
    for (let guard = 0; guard < 40 && (run.status === "queued" || run.status === "running") && now >= run.ready_at; guard++) {
      if (flow) advance(db, run, flow, run.ready_at);
      else {
        advanceLive(run, run.ready_at);
        if ((run.status as RunStatus) === "succeeded") savePath(db, run, run.ready_at);
      }
      changed = true;
    }
  }
  return changed;
};
