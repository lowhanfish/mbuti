/** Simulasi kerja di aplikasi luar: putaran berjalan bertahap seiring waktu. */
import type { AppFile, NamedValue, RunEvent, RunPending, RunStatus } from "@/app/(admin)/admin/kerja-aplikasi/types";
import { newId } from "./context";
import type { MockDatabase } from "./seed";

export interface MockGate {
  at: number;
  kind: "question" | "button" | "approval" | "access";
  /** Untuk `access`: pertanyaan izin yang menyebut nama akun */
  question?: string;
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

export interface MockStepPlan {
  no: number;
  description: string;
  screenshot_url: string;
}

export interface MockBrowserRun {
  id: string;
  organization_id: string;
  agent_id: string;
  account_id: string;
  task_id: string;
  step_id: string;
  answer: string;
  /** Titik berhenti kerja di aplikasi, urut menurut langkah */
  gates?: MockGate[];
  /** Berkas yang diterima dari aplikasi */
  files?: AppFile[];
  status: RunStatus;
  message: string;
  created_by_member_id: string;
  created_at: string;
  finished_at: string | null;
  inputs: NamedValue[];
  events: RunEvent[];
  outputs: NamedValue[];
  pending: RunPending | null;
  /** Langkah yang akan dikerjakan berikutnya */
  plan: MockStepPlan[];
  cursor: number;
  ready_at: number;
  /** Persetujuan atau OTP untuk langkah saat ini sudah diberikan */
  cleared: boolean;
  needs_otp: boolean;
}

const STEP_MS = 1500;
const iso = (ms: number) => new Date(ms).toISOString();
const escapeXml = (value: string) => value.replace(/[<>&"]/g, (c) => `&#${c.charCodeAt(0)};`);

/** Gambar pengganti tangkapan layar. */
export const mockShot = (title: string, line: string) =>
  `data:image/svg+xml;charset=utf-8,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" font-family="sans-serif"><rect width="640" height="400" fill="#f6f5fb"/><rect width="640" height="56" fill="#4c1d95"/><text x="24" y="36" fill="#fff" font-size="20">${escapeXml(title.slice(0, 50))}</text><rect x="40" y="96" width="560" height="260" rx="12" fill="#fff" stroke="#ddd6fe"/><text x="64" y="140" fill="#1f2937" font-size="18">${escapeXml(line.slice(0, 58))}</text><text x="64" y="330" fill="#9ca3af" font-size="14">Tangkapan layar data contoh</text></svg>`
  )}`;

export const logEvent = (run: MockBrowserRun, message: string, status: RunEvent["status"], at: number, step?: MockStepPlan) => {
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

/** Catat satu akses akun brankas: sekali per putaran (PLANNING 0.17 butir 3) */
export const recordAccess = (db: MockDatabase, run: MockBrowserRun, approvedBy: string | null, at: number) => {
  const account = db.vault_accounts.find((a) => a.id === run.account_id);
  if (!account) return;
  const task = db.tasks.find((t) => t.id === run.task_id);
  const nameOf = (memberId: string | null) => {
    const member = db.memberships.find((m) => m.id === memberId);
    return db.users.find((u) => u.id === member?.user_id)?.full_name ?? null;
  };
  account.access_log.unshift({
    id: newId("akses"),
    created_at: iso(at),
    mode: approvedBy ? "ask" : "auto",
    task_id: run.task_id,
    task_title: task?.title ?? "",
    requested_by_name: nameOf(run.created_by_member_id),
    approved_by_name: nameOf(approvedBy),
  });
  account.last_accessed_at = iso(at);
};

/** Role membuka aplikasi dari arahan tugas, bertanya atau minta persetujuan bila perlu. */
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
  const raw: Array<[string, string]> = [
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
    // Brankas "mengubah data: otomatis" menekan tanpa persetujuan
    if (account?.change_mode !== "auto") gates.push({ at: raw.length, kind: "approval" });
  }
  // Brankas "cara akses: tanya dulu": izin diminta sebelum aplikasi dibuka
  if (account?.access_mode !== "auto") {
    gates.unshift({ at: 1, kind: "access", question: `Boleh saya akses ${name} untuk mengerjakan tugas ini? Sesudah diizinkan, saya masuk sendiri.` });
  }
  const run: MockBrowserRun = {
    id: newId("jalan"),
    organization_id: fields.organization_id,
    agent_id: fields.agent_id,
    account_id: fields.account_id,
    step_id: fields.step_id,
    task_id: fields.task_id,
    status: "queued",
    message: "",
    created_by_member_id: fields.member_id,
    created_at: iso(at),
    finished_at: null,
    inputs: [{ label: "Perintah", value: command }],
    events: [],
    outputs: [],
    pending: null,
    plan: raw.map(([, description], i) => ({ no: i + 1, description, screenshot_url: mockShot(name, `${i + 1}. ${description}`) })),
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
  if (account?.access_mode === "auto") recordAccess(db, run, null, at);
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
    pauseLive(run, gate, step, at);
    return;
  }
  logEvent(run, step.description, "done", at, step);
  run.cursor += 1;
  run.ready_at = at + STEP_MS;
};

const pauseLive = (run: MockBrowserRun, gate: MockGate, step: MockStepPlan, at: number) => {
  const kind = gate.kind;
  const shot = mockShot("Menunggu pemilik", step.description);
  const base = { values: [], choices: [], screenshot_url: shot, expires_at: null };
  if (kind === "access") {
    run.status = "waiting_approval";
    run.pending = { ...base, kind, screenshot_url: null, question: gate.question ?? "Boleh saya akses akun ini?" };
  } else if (kind === "approval") {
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
  const waiting = kind === "access" ? "Menunggu izin akses ke akun brankas." : kind === "approval" ? "Menunggu persetujuan sebelum menekan tombol." : "Menunggu jawaban pemilik.";
  logEvent(run, waiting, "waiting", at, step);
};

/** Lanjutkan kerja di aplikasi sesudah dijawab atau disetujui */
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
    agent_id: run.agent_id,
    account_id: run.account_id,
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
    for (let guard = 0; guard < 40 && (run.status === "queued" || run.status === "running") && now >= run.ready_at; guard++) {
      advanceLive(run, run.ready_at);
      if ((run.status as RunStatus) === "succeeded") savePath(db, run, run.ready_at);
      changed = true;
    }
  }
  return changed;
};
