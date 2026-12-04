"use client";

import React, { useState } from "react";
import { confirmAlert } from "@/lib/show_swall";
import { useAuthStore } from "@/store/useAuthStore";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  PageHeader,
  Select,
  Skeleton,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "../../../_components/ui";
import { Icon } from "../../../_components/admin-icons";
import {
  useAddNumber,
  useDeleteNumber,
  useResendCode,
  useResponseGateway,
  useResponseMessages,
  useResponseRequests,
  useResponseWhatsapp,
  useSimulateIncoming,
  useUpdateRoleRule,
  useVerifyNumber,
} from "./hooks/crud";
import { CHANNEL_LABEL, REQUEST_STATUS_LABEL, type NumberItem, type RequestItem, type Summary } from "./types";

const time = (iso: string) => new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));

const STATUS_VARIANT: Record<RequestItem["status"], "warning" | "success" | "neutral" | "danger"> = {
  open: "warning",
  decided: "success",
  superseded: "neutral",
  cancelled: "danger",
};

const Numbers = ({ numbers }: { numbers: NumberItem[] }) => {
  const add = useAddNumber();
  const verify = useVerifyNumber();
  const resend = useResendCode();
  const remove = useDeleteNumber();
  const [phone, setPhone] = useState("");
  const [label, setLabel] = useState("");
  const [codes, setCodes] = useState<Record<string, string>>({});

  return (
    <Card>
      <CardHeader>
        <CardTitle>Nomor WhatsApp</CardTitle>
        <Badge variant="info">{numbers.filter((n) => n.status === "verified").length} terverifikasi</Badge>
      </CardHeader>
      <CardContent className="space-y-5">
        <p className="text-sm text-muted">
          Hanya pesan dari nomor yang sudah terverifikasi yang dianggap sah. Kode verifikasi dikirim ke nomor itu sendiri. Satu nomor boleh dipakai
          beberapa role.
        </p>
        <form
          className="grid gap-3 md:grid-cols-[1fr_1fr_auto] items-end"
          onSubmit={(e) => {
            e.preventDefault();
            add.mutate({ phone, label }, { onSuccess: () => { setPhone(""); setLabel(""); } });
          }}
        >
          <Input label="Nomor" placeholder="0812-3456-7890" value={phone} onChange={(e) => setPhone(e.target.value)} required />
          <Input label="Nama nomor (opsional)" placeholder="HP dinas" value={label} onChange={(e) => setLabel(e.target.value)} />
          <Button type="submit" loading={add.isPending} icon={<Icon name="plus" size={16} />}>
            Tambah dan kirim kode
          </Button>
        </form>

        {numbers.length === 0 ? (
          <EmptyState icon={<Icon name="bell" size={26} />} title="Belum ada nomor" description="Tambahkan nomor Anda untuk menerima permintaan persetujuan lewat WhatsApp." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Nomor</TableHead>
                <TableHead>Pemilik</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Aksi</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {numbers.map((n) => (
                <TableRow key={n.id}>
                  <TableCell>
                    <p className="font-semibold text-ink">{n.phone}</p>
                    {n.label && <p className="text-xs text-muted">{n.label}</p>}
                  </TableCell>
                  <TableCell>{n.member_name}</TableCell>
                  <TableCell>
                    <Badge variant={n.status === "verified" ? "success" : "warning"}>{n.status === "verified" ? "Terverifikasi" : "Menunggu kode"}</Badge>
                  </TableCell>
                  <TableCell>
                    {n.is_mine ? (
                      <div className="flex flex-wrap items-end gap-2">
                        {n.status === "pending" && (
                          <>
                            <Input
                              aria-label={`Kode untuk ${n.phone}`}
                              placeholder="Kode 6 angka"
                              value={codes[n.id] ?? ""}
                              onChange={(e) => setCodes({ ...codes, [n.id]: e.target.value })}
                              className="w-36"
                            />
                            <Button size="sm" loading={verify.isPending} onClick={() => verify.mutate({ id: n.id, code: codes[n.id] ?? "" })}>
                              Verifikasi
                            </Button>
                            <Button size="sm" variant="outline" onClick={() => resend.mutate(n.id)}>
                              Kirim ulang
                            </Button>
                          </>
                        )}
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={async () => {
                            if (await confirmAlert("Hapus nomor?", `${n.phone} tidak lagi menerima permintaan persetujuan.`, "Ya, hapus")) remove.mutate(n.id);
                          }}
                        >
                          Hapus
                        </Button>
                      </div>
                    ) : (
                      <span className="text-xs text-muted">Milik anggota lain</span>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
};

const RoleRules = ({ summary }: { summary: Summary }) => {
  const update = useUpdateRoleRule();
  const verified = summary.numbers.filter((n) => n.status === "verified");
  return (
    <Card>
      <CardHeader>
        <CardTitle>Aturan per role</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted">
          Setiap role punya satu pemilik. Hasil role yang bergerbang dilaporkan dulu ke pemiliknya; relasi berikutnya baru berjalan setelah pemilik
          setuju (atau berpesan &quot;kerjakan semuanya, saya lihat di akhir&quot;).
        </p>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Role</TableHead>
              <TableHead>Pemilik</TableHead>
              <TableHead>Nomor persetujuan</TableHead>
              <TableHead>Laporkan dulu ke pemilik</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {summary.roles.map((r) => (
              <TableRow key={r.agent_id}>
                <TableCell>
                  <p className="font-semibold text-ink">{r.agent_name}</p>
                  <p className="text-xs text-muted">{r.agent_title}</p>
                </TableCell>
                <TableCell>{r.owner_name ?? <span className="text-muted">Belum ada</span>}</TableCell>
                <TableCell>
                  <Select
                    aria-label={`Nomor untuk ${r.agent_name}`}
                    disabled={!r.can_edit}
                    value={r.number_id ?? ""}
                    onChange={(e) => update.mutate({ roleId: r.agent_id, number_id: e.target.value || null, owner_gate: r.owner_gate })}
                    options={[{ value: "", label: "Nomor pertama pemilik" }, ...verified.filter((n) => n.member_id === r.owner_member_id || !r.owner_member_id).map((n) => ({ value: n.id, label: n.phone }))]}
                  />
                </TableCell>
                <TableCell>
                  <label className="inline-flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={r.owner_gate}
                      disabled={!r.can_edit}
                      onChange={(e) => update.mutate({ roleId: r.agent_id, number_id: r.number_id, owner_gate: e.target.checked })}
                    />
                    {r.owner_gate ? "Ya" : "Tidak"}
                  </label>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
};

const Requests = ({ requests }: { requests: RequestItem[] }) => (
  <Card>
    <CardHeader>
      <CardTitle>Permintaan persetujuan lewat WhatsApp</CardTitle>
    </CardHeader>
    <CardContent>
      {requests.length === 0 ? (
        <EmptyState icon={<Icon name="approval" size={26} />} title="Belum ada permintaan" description="Permintaan muncul saat hasil sebuah role menunggu keputusan pemiliknya." />
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Kode</TableHead>
              <TableHead>Pekerjaan</TableHead>
              <TableHead>Pemilik</TableHead>
              <TableHead>Versi</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Dikirim</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {requests.map((r) => (
              <TableRow key={r.id}>
                <TableCell className="font-mono font-semibold">{r.code}</TableCell>
                <TableCell>
                  <p className="font-semibold text-ink">{r.task_title}</p>
                  <p className="text-xs text-muted">dari {r.agent_name}</p>
                </TableCell>
                <TableCell>{r.member_name}</TableCell>
                <TableCell>v{r.version}</TableCell>
                <TableCell>
                  <Badge variant={STATUS_VARIANT[r.status]}>{REQUEST_STATUS_LABEL[r.status]}</Badge>
                  {r.reminders > 0 && <p className="text-xs text-muted mt-1">sudah diingatkan</p>}
                </TableCell>
                <TableCell className="text-xs text-muted">{time(r.created_at)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </CardContent>
  </Card>
);

const Simulator = ({ numbers }: { numbers: NumberItem[] }) => {
  const { Messages } = useResponseMessages(true);
  const simulate = useSimulateIncoming();
  const verified = numbers.filter((n) => n.status === "verified");
  const [phone, setPhone] = useState("");
  const [text, setText] = useState("");
  const [replyTo, setReplyTo] = useState("");
  const chosen = phone || verified[0]?.phone || "";
  const replies = Messages.filter((m) => m.direction === "out" && m.request_code && m.phone === chosen);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Kotak pesan tiruan</CardTitle>
        <Badge variant="accent">Hanya uji</Badge>
      </CardHeader>
      <CardContent className="space-y-5">
        <p className="text-sm text-muted">
          Kanal tiruan tidak mengirim ke WhatsApp sungguhan. Pesan keluar tercatat di bawah; Anda bisa mengetik balasan seolah-olah dari nomor
          pemilik, lewat jalur pembacaan yang sama dengan kanal sungguhan.
        </p>
        <form
          className="grid gap-3 md:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault();
            simulate.mutate({ phone: chosen, text, reply_to_ref: replyTo || undefined }, { onSuccess: () => setText("") });
          }}
        >
          <Select
            label="Dikirim dari nomor"
            value={chosen}
            onChange={(e) => setPhone(e.target.value)}
            options={[...verified.map((n) => ({ value: n.phone, label: `${n.phone} (${n.member_name})` })), { value: "6289999999999", label: "6289999999999 (nomor asing)" }]}
          />
          <Select
            label="Balas pada pesan (reply)"
            value={replyTo}
            onChange={(e) => setReplyTo(e.target.value)}
            options={[{ value: "", label: "Tanpa balasan" }, ...replies.map((m) => ({ value: m.provider_ref ?? "", label: `${m.request_code} · ${time(m.created_at)}` }))]}
          />
          <div className="md:col-span-2">
            <Input label="Isi pesan" placeholder="mis. #SETUJU-K014, atau: oke, saya setuju" value={text} onChange={(e) => setText(e.target.value)} required />
          </div>
          <div>
            <Button type="submit" loading={simulate.isPending} icon={<Icon name="arrow" size={16} />}>
              Kirim sebagai pemilik
            </Button>
          </div>
        </form>

        <div className="space-y-2 max-h-[420px] overflow-y-auto">
          {Messages.length === 0 && <p className="text-sm text-muted">Belum ada pesan.</p>}
          {Messages.map((m) => (
            <div key={m.id} className={`rounded-2xl border border-line/70 p-3 text-sm ${m.direction === "out" ? "bg-brand-soft/40" : "bg-surface/60"}`}>
              <div className="flex items-center justify-between gap-2 text-xs text-muted mb-1">
                <span>
                  {m.direction === "out" ? "MBUTI → " : "← "}
                  {m.phone}
                  {m.request_code ? ` · ${m.request_code}` : ""}
                </span>
                <span>
                  {m.outcome ? `${m.outcome} · ` : ""}
                  {time(m.created_at)}
                </span>
              </div>
              <p className="whitespace-pre-line text-ink">{m.body}</p>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
};

const GATEWAY_BADGE = {
  offline: { variant: "danger", label: "Layanan mati" },
  starting: { variant: "warning", label: "Menyiapkan" },
  waiting: { variant: "warning", label: "Menunggu pindai QR" },
  connected: { variant: "success", label: "Tertaut" },
} as const;

const Gateway = () => {
  const { Gateway: gateway, isLoading } = useResponseGateway(true);
  const badge = gateway ? GATEWAY_BADGE[gateway.state] : null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Nomor gateway</CardTitle>
        {badge && (
          <Badge variant={badge.variant} dot>
            {badge.label}
          </Badge>
        )}
      </CardHeader>
      <CardContent className="space-y-4 text-sm text-muted">
        <p>
          Nomor WhatsApp yang dipakai MBUTI untuk mengirim permintaan persetujuan dan menerima balasan. Gunakan nomor khusus uji, bukan nomor pribadi
          pemilik role: akun tidak resmi bisa diblokir WhatsApp.
        </p>
        {isLoading || !gateway ? (
          <Skeleton className="h-40 rounded-2xl" />
        ) : gateway.state === "connected" ? (
          <p className="text-ink">
            Tertaut dengan nomor <strong>{gateway.phone ?? "(tidak diketahui)"}</strong>. Untuk mengganti nomor, keluarkan perangkat ini dari WhatsApp
            &gt; Perangkat tertaut di ponsel itu, lalu QR baru akan muncul di sini.
          </p>
        ) : gateway.state === "waiting" && gateway.qr_svg ? (
          <div className="flex flex-col gap-4 md:flex-row md:items-start">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={gateway.qr_svg} alt="QR untuk menautkan WhatsApp" className="h-56 w-56 rounded-2xl border border-line/70 bg-white p-2" />
            <ol className="list-decimal space-y-1 pl-5 text-ink">
              <li>Buka WhatsApp di ponsel nomor gateway.</li>
              <li>
                Pilih <strong>Perangkat tertaut</strong> lalu <strong>Tautkan perangkat</strong>.
              </li>
              <li>Pindai QR ini. QR berganti sendiri beberapa saat sekali; halaman ini ikut memperbaruinya.</li>
            </ol>
          </div>
        ) : gateway.state === "starting" ? (
          <p>Layanan WhatsApp menyala dan sedang menyiapkan sambungan; QR muncul dalam beberapa detik.</p>
        ) : (
          <p className="text-ink">
            Layanan WhatsApp (<code>whatsapp-gateway</code>) tidak bisa dihubungi. Nyalakan dengan <code>./jalankan.sh --wa</code>, atau periksa
            <code> WA_GATEWAY_URL</code> dan <code>WA_GATEWAY_SECRET</code> di <code>server/.env</code>.
          </p>
        )}
      </CardContent>
    </Card>
  );
};

export default function PengaturanWhatsappPage() {
  const accessRole = useAuthStore((state) => state.user?.access_role);
  const manager = accessRole === "owner" || accessRole === "admin";
  const { Summary, isLoading, isError, error, refetch } = useResponseWhatsapp();
  const { Requests: requestList } = useResponseRequests();

  return (
    <div className="space-y-6">
      <PageHeader
        title="WhatsApp"
        description="Pemilik role menyetujui hasil lewat WhatsApp: kode per pekerjaan dan versi, balasan atau tagar, dan catatan persetujuan yang tersimpan di MBUTI sendiri."
        badge={Summary ? <Badge variant={Summary.channel === "mock" ? "accent" : "info"}>{CHANNEL_LABEL[Summary.channel]}</Badge> : undefined}
      />
      {isError ? (
        <Card>
          <EmptyState
            icon={<Icon name="bell" size={26} />}
            title="Pengaturan WhatsApp gagal dimuat"
            description={error instanceof Error ? error.message : undefined}
            action={<Button variant="outline" onClick={() => refetch()}>Coba lagi</Button>}
          />
        </Card>
      ) : isLoading || !Summary ? (
        <div className="space-y-4" role="status" aria-label="Memuat WhatsApp">
          <Skeleton className="h-64 rounded-3xl" />
          <Skeleton className="h-64 rounded-3xl" />
        </div>
      ) : (
        <>
          <Card>
            <CardContent className="text-sm text-muted space-y-1">
              <p>
                <strong className="text-ink">Isi dokumen tidak dikirim lewat WhatsApp.</strong> Pesan hanya memuat kode, ringkasan pendek, dan tautan ke aplikasi.
              </p>
              <p>Pesan yang tidak jelas (tanpa kode atau balasan, atau ada beberapa pekerjaan menunggu) dijawab dengan pertanyaan; ambigu tidak pernah dianggap setuju.</p>
            </CardContent>
          </Card>
          {Summary.channel === "unofficial" && manager && <Gateway />}
          <Numbers numbers={Summary.numbers} />
          <RoleRules summary={Summary} />
          <Requests requests={requestList} />
          {Summary.simulator && manager && <Simulator numbers={Summary.numbers} />}
        </>
      )}
    </div>
  );
}
