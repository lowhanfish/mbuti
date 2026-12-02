"use client";

import React, { useState } from "react";
import { useAuthStore } from "@/store/useAuthStore";
import { Badge, Button, Card, CardContent, EmptyState, PageHeader, Skeleton, Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../../_components/ui";
import { Icon } from "../../../_components/admin-icons";
import { useResponseDownloads, useResponseRecords } from "./hooks/crud";
import { DECISION_LABEL, KIND_LABEL, type RecordItem } from "./types";

const time = (iso: string) =>
  new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date(iso));

const TONE: Record<RecordItem["decision"], "success" | "danger" | "warning"> = { approved: "success", rejected: "danger", revise: "warning" };

const Records = () => {
  const { Records, isLoading, isError, error, refetch } = useResponseRecords();
  const [open, setOpen] = useState<string | null>(null);
  if (isError)
    return (
      <EmptyState
        icon={<Icon name="shield" size={26} />}
        title="Catatan gagal dimuat"
        description={error instanceof Error ? error.message : undefined}
        action={<Button variant="outline" onClick={() => refetch()}>Coba lagi</Button>}
      />
    );
  if (isLoading) return <Skeleton className="h-56 rounded-3xl" />;
  if (Records.length === 0) return <EmptyState icon={<Icon name="approval" size={26} />} title="Belum ada keputusan" description="Setiap persetujuan, lewat aplikasi maupun WhatsApp, tercatat di sini." />;
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Waktu</TableHead>
          <TableHead>Pemilik</TableHead>
          <TableHead>Pekerjaan</TableHead>
          <TableHead>Keputusan</TableHead>
          <TableHead>Jalur</TableHead>
          <TableHead>Rincian</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {Records.map((r) => (
          <React.Fragment key={r.id}>
            <TableRow>
              <TableCell className="text-xs text-muted">{time(r.decided_at)}</TableCell>
              <TableCell>
                <p className="font-semibold text-ink">{r.member_name}</p>
                {r.phone && <p className="text-xs text-muted">{r.phone}</p>}
              </TableCell>
              <TableCell>
                <p className="text-ink">{r.task_title}</p>
                <p className="text-xs text-muted">
                  versi {r.version}
                  {r.code ? ` · ${r.code}` : ""}
                </p>
              </TableCell>
              <TableCell>
                <Badge variant={TONE[r.decision]}>{DECISION_LABEL[r.decision]}</Badge>
              </TableCell>
              <TableCell>{r.channel === "whatsapp" ? "WhatsApp" : "Aplikasi"}</TableCell>
              <TableCell>
                <Button size="sm" variant="ghost" onClick={() => setOpen(open === r.id ? null : r.id)}>
                  {open === r.id ? "Tutup" : "Lihat"}
                </Button>
              </TableCell>
            </TableRow>
            {open === r.id && (
              <TableRow>
                <TableCell colSpan={6}>
                  <div className="space-y-2 text-sm">
                    <p>
                      <span className="text-muted">Isi pesan atau catatan: </span>
                      <span className="text-ink">{r.message || "(kosong)"}</span>
                    </p>
                    <p className="text-muted">Yang ditampilkan kepadanya saat memutuskan:</p>
                    <pre className="rounded-2xl bg-surface/70 border border-line/70 p-3 text-xs whitespace-pre-wrap break-words">{JSON.stringify(r.shown, null, 2)}</pre>
                  </div>
                </TableCell>
              </TableRow>
            )}
          </React.Fragment>
        ))}
      </TableBody>
    </Table>
  );
};

const Downloads = () => {
  const { Downloads, isLoading } = useResponseDownloads(true);
  if (isLoading) return <Skeleton className="h-40 rounded-3xl" />;
  if (Downloads.length === 0) return <EmptyState icon={<Icon name="book" size={26} />} title="Belum ada unduhan" description="Siapa mengunduh berkas apa, dan kapan, tercatat di sini." />;
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Waktu</TableHead>
          <TableHead>Pengunduh</TableHead>
          <TableHead>Jenis</TableHead>
          <TableHead>Berkas</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {Downloads.map((d) => (
          <TableRow key={d.id}>
            <TableCell className="text-xs text-muted">{time(d.created_at)}</TableCell>
            <TableCell className="font-semibold text-ink">{d.member_name}</TableCell>
            <TableCell>{KIND_LABEL[d.kind]}</TableCell>
            <TableCell>{d.file_name}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
};

export default function AkuntabilitasPage() {
  const accessRole = useAuthStore((state) => state.user?.access_role);
  const manager = accessRole === "owner" || accessRole === "admin";
  const [tab, setTab] = useState<"persetujuan" | "unduhan">("persetujuan");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Catatan Akuntabilitas"
        description="Siapa memutuskan apa, untuk versi berapa, dengan pesan apa, dan apa yang ditampilkan kepadanya. Ditulis MBUTI sendiri, tidak bergantung pada riwayat WhatsApp."
      />
      <Card>
        <div className="flex gap-2 px-5 pt-4">
          <Button size="sm" variant={tab === "persetujuan" ? "primary" : "ghost"} onClick={() => setTab("persetujuan")}>
            Persetujuan
          </Button>
          {manager && (
            <Button size="sm" variant={tab === "unduhan" ? "primary" : "ghost"} onClick={() => setTab("unduhan")}>
              Unduhan berkas
            </Button>
          )}
        </div>
        <CardContent>{tab === "persetujuan" ? <Records /> : <Downloads />}</CardContent>
      </Card>
    </div>
  );
}
