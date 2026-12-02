// Layanan WhatsApp tidak resmi untuk MBUTI (uji coba). Memegang sesi yang ditautkan lewat QR dan hanya
// berbicara HTTP dengan backend MBUTI:
//   POST /kirim  {to, text}                      -> {id}            (backend -> WhatsApp)
//   GET  /status                                  -> {connected, qr} (butuh rahasia)
//   webhook ke BACKEND_URL/api/v1/whatsapp/webhook/unofficial  {from, text, id, replyTo}  (WhatsApp -> backend)
// Kedua arah memakai header X-Gateway-Secret yang sama dengan WA_GATEWAY_SECRET di backend.
// Akun tidak resmi bisa diblokir WhatsApp; pakai nomor khusus uji dan data tidak sensitif.
import http from "node:http";
import { timingSafeEqual } from "node:crypto";
import makeWASocket, { DisconnectReason, useMultiFileAuthState } from "@whiskeysockets/baileys";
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

const textOf = (message) =>
  message?.conversation ?? message?.extendedTextMessage?.text ?? message?.imageMessage?.caption ?? "";

const replyOf = (message) => message?.extendedTextMessage?.contextInfo?.stanzaId ?? null;

async function forward(msg) {
  const text = textOf(msg.message);
  // Hanya teks dari percakapan pribadi; grup dan status diabaikan
  if (!text || !msg.key.remoteJid?.endsWith("@s.whatsapp.net")) return;
  try {
    await fetch(`${BACKEND}/api/v1/whatsapp/webhook/unofficial`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Gateway-Secret": SECRET },
      body: JSON.stringify({ from: msg.key.remoteJid, text, id: msg.key.id, replyTo: replyOf(msg.message) }),
    });
  } catch (error) {
    console.error("Gagal meneruskan pesan ke backend:", error.message);
  }
}

async function start() {
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  sock = makeWASocket({ auth: state, logger, printQRInTerminal: false, markOnlineOnConnect: false });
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
      if (code !== DisconnectReason.loggedOut) setTimeout(start, 3000);
      else console.error("Sesi keluar. Hapus folder auth lalu pindai QR lagi.");
    }
  });
  sock.ev.on("messages.upsert", ({ messages, type }) => {
    if (type !== "notify") return;
    for (const msg of messages) if (!msg.key.fromMe) void forward(msg);
  });
}

const readJson = (req) =>
  new Promise((resolve, reject) => {
    let raw = "";
    req.on("data", (chunk) => {
      raw += chunk;
      if (raw.length > 100_000) reject(new Error("terlalu besar"));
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
      if (req.method === "GET" && req.url === "/status") return send(res, 200, { connected, qr: lastQr });
      if (req.method === "POST" && req.url === "/kirim") {
        const { to, text } = await readJson(req);
        if (!connected || !/^\d{8,15}$/.test(String(to)) || !text) return send(res, 409, { error: "belum siap" });
        const sent = await sock.sendMessage(`${to}@s.whatsapp.net`, { text: String(text) });
        return send(res, 200, { id: sent?.key?.id ?? null });
      }
      return send(res, 404, { error: "tidak ditemukan" });
    } catch (error) {
      return send(res, 500, { error: error.message });
    }
  })
  .listen(PORT, HOST, () => console.log(`Layanan WhatsApp mendengarkan di http://${HOST}:${PORT}`));

void start();
