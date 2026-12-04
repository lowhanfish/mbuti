"use client";

import React, { useState } from "react";
import { Badge, Card, CardContent, CardHeader, CardTitle } from "../../../../_components/ui";
import { Icon } from "../../../../_components/admin-icons";
import { useResponseWaTalks } from "../../hooks/wa";
import type { WaTalk, WaTalkMessage } from "../../types";

const STATUS: Record<WaTalk["status"], { label: string; variant: "warning" | "success" | "neutral" }> = {
  open: { label: "Menunggu keputusan", variant: "warning" },
  decided: { label: "Diputuskan", variant: "success" },
  superseded: { label: "Diganti versi baru", variant: "neutral" },
  cancelled: { label: "Dihentikan", variant: "neutral" },
};

const time = (iso: string) =>
  new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));

/** Tebal dan miring ala WhatsApp (*teks*, _teks_) ditampilkan apa adanya tanpa tanda bintang */
function WaText({ text }: { text: string }) {
  const parts = text.split(/(\*[^*\n]+\*|_[^_\n]+_)/g);
  return (
    <>
      {parts.map((part, i) =>
        /^\*[^*\n]+\*$/.test(part) ? (
          <strong key={i}>{part.slice(1, -1)}</strong>
        ) : /^_[^_\n]+_$/.test(part) ? (
          <em key={i}>{part.slice(1, -1)}</em>
        ) : (
          <React.Fragment key={i}>{part}</React.Fragment>
        ),
      )}
    </>
  );
}

function Bubble({ message }: { message: WaTalkMessage }) {
  const mine = message.direction === "in";
  return (
    <li className={`flex ${mine ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm ${mine ? "bg-brand/10 text-ink" : "bg-surface-2 border border-line text-ink"}`}>
        <p className="text-[11px] font-semibold text-faint mb-1">
          {message.author} · {time(message.created_at)}
        </p>
        {message.file_name ? (
          <p className="flex items-center gap-1.5 font-medium">
            <Icon name="book" size={14} /> {message.file_name}
          </p>
        ) : (
          <p className="whitespace-pre-wrap break-words leading-relaxed">
            <WaText text={message.body} />
          </p>
        )}
      </div>
    </li>
  );
}

/**
 * Pertanyaan pemilik dan jawaban role lewat WhatsApp, per pekerjaan. Tertutup secara bawaan agar
 * halaman tugas tetap ringkas; dibuka bila perlu diperiksa (PLANNING 0.15).
 */
export default function WaTalks({ taskId }: { taskId: string }) {
  const [open, setOpen] = useState(false);
  const { Talks } = useResponseWaTalks(taskId, open);
  const count = Talks.reduce((n, t) => n + t.messages.length, 0);
  if (Talks.length === 0) return null;

  return (
    <Card>
      <CardHeader>
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex w-full items-center justify-between gap-3 text-left">
          <CardTitle>Diskusi WhatsApp ({count})</CardTitle>
          <span className="flex items-center gap-1.5 text-xs font-semibold text-brand">
            {open ? "Sembunyikan" : "Tampilkan diskusi"}
            <Icon name="chevron" size={16} className={`transition-transform ${open ? "rotate-180" : ""}`} />
          </span>
        </button>
      </CardHeader>
      {open && (
        <CardContent className="space-y-5">
          {Talks.map((talk) => (
            <section key={talk.code} className="space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-semibold text-ink">
                  {talk.code} · versi {talk.version}
                  {talk.agent_name && <span className="text-muted font-normal"> · {talk.agent_name}</span>}
                </p>
                <Badge size="sm" variant={STATUS[talk.status].variant}>
                  {STATUS[talk.status].label}
                </Badge>
              </div>
              <ul className="space-y-2">
                {talk.messages.map((m, i) => (
                  <Bubble key={`${m.created_at}-${i}`} message={m} />
                ))}
              </ul>
            </section>
          ))}
        </CardContent>
      )}
    </Card>
  );
}
