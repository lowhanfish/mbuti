// Layanan WhatsApp tidak resmi untuk MBUTI (uji coba). Memegang sesi yang ditautkan lewat QR dan hanya
// berbicara HTTP dengan backend MBUTI:
//   POST /kirim  {to, text}                      -> {id}            (backend -> WhatsApp)
//   POST /kirim-berkas {to, data(base64), fileName, mimetype, caption} -> {id}
//   GET  /status                                  -> {connected, qr, phone} (butuh rahasia)
//   webhook ke BACKEND_URL/api/v1/whatsapp/webhook/unofficial  {from, text, media, id, replyTo}  (WhatsApp -> backend)
// Kedua arah memakai header X-Gateway-Secret yang sama dengan WA_GATEWAY_SECRET di backend.
// Akun tidak resmi bisa diblokir WhatsApp; pakai nomor khusus uji dan data tidak sensitif.
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { timingSafeEqual } from "node:crypto";
import makeWASocket, { DisconnectReason, fetchLatestWaWebVersion, useMultiFileAuthState, downloadMediaMessage } from "@whiskeysockets/baileys";
import pino from "pino";
import qrcode from "qrcode-terminal";

const PORT = Number(process.env.PORT ?? 8787);
const HOST = process.env.HOST ?? "127.0.0.1";
const SECRET = process.env.WA_GATEWAY_SECRET ?? "";
const BACKEND = (process.env.BACKEND_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");
const AUTH_DIR = process.env.AUTH_DIR ?? "./auth";

if (!SECRET) {
  console.error("WA_GATEWAY_SECRET wajib diisi (sama dengan di backend).");
  process.exit(1);
}

const logger = pino({ level: process.env.LOG_LEVEL ?? "warn" });
let sock = null;
let connected = false;
let lastQr = null;

const sameSecret = (given) => {
  const a = Buffer.from(String(given ?? ""));
  const b = Buffer.from(SECRET);
  return a.length === b.length && timingSafeEqual(a, b);
};

const documentOf = (message) =>
  message?.documentMessage ?? message?.documentWithCaptionMessage?.message?.documentMessage ?? null;

const textOf = (message) =>
  message?.conversation ?? message?.extendedTextMessage?.text ?? message?.imageMessage?.caption ?? documentOf(message)?.caption ?? "";

const replyOf = (message) => message?.extendedTextMessage?.contextInfo?.stanzaId ?? null;

// Pengirim sebagai nomor@s.whatsapp.net. WhatsApp kini bisa memakai alamat samaran (@lid) untuk percakapan
// pribadi; nomor aslinya ada di key.remoteJidAlt (Baileys 7). Grup, status, dan @lid tanpa nomor diabaikan.
const senderOf = (key) => {
  const jid = key.remoteJid ?? "";
  if (jid.endsWith("@s.whatsapp.net")) return jid;
  const alt = key.remoteJidAlt ?? key.senderPn;
  if (jid.endsWith("@lid") && alt?.endsWith("@s.whatsapp.net")) return alt;
  return null;
};

// Pesan masuk terakhir per nomor: dipakai untuk tanda dibaca dan "sedang mengetik" di percakapan
// yang sama (bisa beralamat @lid). Yang memintanya backend, dan hanya untuk nomor terverifikasi.
const inbound = new Map(); // id pesan -> key
const chatOf = new Map(); // nomor -> jid percakapan
const typingTimers = new Map();

function noteInbound(msg, from) {
  inbound.set(msg.key.id, msg.key);
  if (inbound.size > 200) inbound.delete(inbound.keys().next().value);
  chatOf.set(from.split("@")[0], msg.key.remoteJid);
}

const chatJid = (to) => chatOf.get(String(to)) ?? `${to}@s.whatsapp.net`;

// Gateway biasanya "tidak daring" agar notifikasi di HP nomor MBUTI tetap muncul. "Sedang mengetik"
// hanya tampil saat daring, jadi gateway daring sebentar selama mengetik, lalu kembali tidak daring.
let offlineTimer = null;

async function presence(to, state) {
  const jid = chatJid(to);
  clearTimeout(typingTimers.get(jid));
  clearTimeout(offlineTimer);
  try {
    if (state === "composing") {
      await sock.sendPresenceUpdate("available");
      await sock.sendPresenceUpdate("composing", jid);
      // WhatsApp mematikan sendiri "sedang mengetik" sekitar 25 detik; kita akhiri lebih dulu
      typingTimers.set(jid, setTimeout(() => void presence(to, "paused"), 20_000));
    } else {
      await sock.sendPresenceUpdate("paused", jid);
      offlineTimer = setTimeout(() => void sock.sendPresenceUpdate("unavailable").catch(() => {}), 10_000);
    }
  } catch (error) {
    console.warn(`Tanda ${state} gagal: ${error.message}`);
  }
}

// Jeda mengetik sebelum balasan, sebanding panjang teks: 0,8 sampai 3,5 detik
const typingDelay = (text) => Math.min(800 + String(text).length * 15, 3500);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Gambar ikut diteruskan (mis. kop surat). Berkas lain hanya diberitahukan jenisnya, agar pengirim
// dijawab dengan jujur bahwa berkasnya belum bisa dibaca.
const MAX_IMAGE_BYTES = 2_000_000;
const OTHER_MEDIA = ["documentMessage", "documentWithCaptionMessage", "videoMessage", "audioMessage", "stickerMessage"];

// Hanya berkas skill (.md) yang diteruskan isinya; dokumen lain dijawab belum bisa dibaca.
const MAX_SKILL_BYTES = 60_000;

async function mediaOf(msg) {
  const file = documentOf(msg.message);
  if (file?.fileName?.toLowerCase().endsWith(".md") && Number(file.fileLength ?? 0) <= MAX_SKILL_BYTES) {
    try {
      const data = await downloadMediaMessage(msg, "buffer", {}, { logger, reuploadRequest: sock.updateMediaMessage });
      return { kind: "document", name: file.fileName, data: data.toString("base64") };
    } catch (error) {
      console.warn(`Berkas gagal diambil: ${error.message}`);
      return { kind: "failed" };
    }
  }
  const image = msg.message?.imageMessage;
  if (!image) return OTHER_MEDIA.some((kind) => msg.message?.[kind]) ? { kind: "other" } : null;
  if (Number(image.fileLength ?? 0) > MAX_IMAGE_BYTES) return { kind: "too_large" };
  try {
    const data = await downloadMediaMessage(msg, "buffer", {}, { logger, reuploadRequest: sock.updateMediaMessage });
    return { kind: "image", data: data.toString("base64") };
  } catch (error) {
    console.warn(`Gambar gagal diambil: ${error.message}`);
    return { kind: "failed" };
  }
}

async function forward(msg) {
  const text = textOf(msg.message);
  const from = senderOf(msg.key);
  if (!from) {
    console.warn(`Pesan diabaikan: pengirim ${msg.key.remoteJid} bukan percakapan pribadi atau tanpa nomor.`);
    return;
  }
  const media = await mediaOf(msg);
  if (!text && !media) return;
  noteInbound(msg, from);
  console.log(`Pesan masuk dari ${from.split("@")[0]}, diteruskan ke backend.`);
  try {
    const res = await fetch(`${BACKEND}/api/v1/whatsapp/webhook/unofficial`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Gateway-Secret": SECRET },
      body: JSON.stringify({ from, text, media, id: msg.key.id, replyTo: replyOf(msg.message) }),
    });
    if (!res.ok) console.error(`Backend menolak pesan masuk (HTTP ${res.status}).`);
  } catch (error) {
    console.error("Gagal meneruskan pesan ke backend:", error.message);
  }
}

// Versi WhatsApp Web bawaan pustaka cepat usang, dan WhatsApp menolak sambungan dengan versi lama
// ("Connection Failure"). Ambil versi terbaru sekali; bila gagal, pakai bawaan pustaka.
let waVersion;
async function webVersion() {
  if (waVersion !== undefined) return waVersion;
  try {
    const { version } = await fetchLatestWaWebVersion({});
    waVersion = version;
    console.log(`Versi WhatsApp Web: ${version.join(".")}`);
  } catch (error) {
    waVersion = null;
    console.warn("Versi WhatsApp Web terbaru tidak bisa diambil; memakai bawaan pustaka:", error.message);
  }
  return waVersion;
}

// Pesan keluar yang pernah dikirim, menurut id. Bila ponsel penerima gagal membuka enkripsinya, ponsel itu
// meminta kirim ulang dan Baileys mengambil isinya lewat getMessage; tanpa ini pesan macet di
// "Menunggu pesan ini". Disimpan juga di folder auth agar tetap ada setelah layanan dinyalakan ulang.
const SENT_FILE = path.join(AUTH_DIR, "pesan-terkirim.json");
const SENT_MAX = 500;
const sentStore = new Map();
try {
  for (const [id, message] of JSON.parse(fs.readFileSync(SENT_FILE, "utf8"))) sentStore.set(id, message);
} catch {
  // belum ada berkas
}

function remember(sent) {
  if (!sent?.key?.id || !sent.message) return;
  sentStore.set(sent.key.id, sent.message);
  while (sentStore.size > SENT_MAX) sentStore.delete(sentStore.keys().next().value);
  try {
    fs.writeFileSync(SENT_FILE, JSON.stringify([...sentStore]));
  } catch (error) {
    console.warn("Pesan terkirim tidak bisa disimpan:", error.message);
  }
}

async function getMessage(key) {
  const message = sentStore.get(key.id);
  if (message) console.log(`Ponsel penerima meminta kirim ulang pesan ${key.id}; dikirim ulang.`);
  return message;
}

async function start() {
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  const version = await webVersion();
  sock = makeWASocket({
    auth: state,
    logger,
    printQRInTerminal: false,
    markOnlineOnConnect: false,
    getMessage,
    ...(version ? { version } : {}),
  });
  sock.ev.on("creds.update", saveCreds);
  sock.ev.on("connection.update", ({ connection, lastDisconnect, qr }) => {
    if (qr) {
      lastQr = qr;
      console.log("Pindai QR ini dari WhatsApp > Perangkat tertaut:");
      qrcode.generate(qr, { small: true });
    }
    if (connection === "open") {
      connected = true;
      lastQr = null;
      console.log("WhatsApp tertaut.");
    }
    if (connection === "close") {
      connected = false;
      const code = lastDisconnect?.error?.output?.statusCode;
      console.warn(`Sambungan WhatsApp terputus (kode ${code ?? "?"}): ${lastDisconnect?.error?.message ?? ""}`);
      if (code !== DisconnectReason.loggedOut) setTimeout(start, 3000);
      else console.error("Sesi keluar. Hapus folder auth lalu pindai QR lagi.");
    }
  });
  sock.ev.on("messages.upsert", ({ messages, type }) => {
    if (type !== "notify") return;
    for (const msg of messages) if (!msg.key.fromMe) void forward(msg);
  });
}

// Berkas dikirim sebagai base64 di dalam JSON: 25 MB cukup untuk hasil 10 MB setelah dikodekan
const readJson = (req, limit = 100_000) =>
  new Promise((resolve, reject) => {
    let raw = "";
    req.on("data", (chunk) => {
      raw += chunk;
      if (raw.length > limit) reject(new Error("terlalu besar"));
    });
    req.on("end", () => {
      try {
        resolve(JSON.parse(raw || "{}"));
      } catch (error) {
        reject(error);
      }
    });
  });

const send = (res, status, body) => {
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body));
};

http
  .createServer(async (req, res) => {
    if (!sameSecret(req.headers["x-gateway-secret"])) return send(res, 403, { error: "ditolak" });
    try {
      if (req.method === "GET" && req.url === "/status") {
        // sock.user.id berbentuk 62812...:7@s.whatsapp.net; yang dikirim hanya nomornya
        const phone = connected ? (sock?.user?.id ?? "").split(/[:@]/)[0] || null : null;
        return send(res, 200, { connected, qr: lastQr, phone });
      }
      if (req.method === "POST" && req.url === "/kirim") {
        const { to, text } = await readJson(req);
        if (!connected || !/^\d{8,15}$/.test(String(to)) || !text) return send(res, 409, { error: "belum siap" });
        await presence(to, "composing");
        await sleep(typingDelay(text));
        const sent = await sock.sendMessage(`${to}@s.whatsapp.net`, { text: String(text) });
        remember(sent);
        await presence(to, "paused");
        return send(res, 200, { id: sent?.key?.id ?? null });
      }
      if (req.method === "POST" && req.url === "/mengetik") {
        const { to, id } = await readJson(req);
        if (!connected || !/^\d{8,15}$/.test(String(to))) return send(res, 409, { error: "belum siap" });
        const key = id ? inbound.get(String(id)) : null;
        if (key) await sock.readMessages([key]).catch((error) => console.warn(`Tanda dibaca gagal: ${error.message}`));
        await presence(to, "composing");
        return send(res, 200, { ok: true });
      }
      if (req.method === "POST" && req.url === "/kirim-berkas") {
        const { to, data, fileName, mimetype, caption } = await readJson(req, 25_000_000);
        if (!connected || !/^\d{8,15}$/.test(String(to)) || !data || !fileName) {
          return send(res, 409, { error: "belum siap" });
        }
        const sent = await sock.sendMessage(`${to}@s.whatsapp.net`, {
          document: Buffer.from(String(data), "base64"),
          fileName: String(fileName),
          mimetype: String(mimetype || "application/octet-stream"),
          caption: caption ? String(caption) : undefined,
        });
        remember(sent);
        return send(res, 200, { id: sent?.key?.id ?? null });
      }
      return send(res, 404, { error: "tidak ditemukan" });
    } catch (error) {
      return send(res, 500, { error: error.message });
    }
  })
  .listen(PORT, HOST, () => console.log(`Layanan WhatsApp mendengarkan di http://${HOST}:${PORT}`));

void start();
