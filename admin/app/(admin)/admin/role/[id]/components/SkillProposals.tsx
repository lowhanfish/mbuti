"use client";

import React, { useState } from "react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Textarea } from "../../../../_components/ui";
import { Icon } from "../../../../_components/admin-icons";
import { PROPOSAL_STATUS_LABEL, type SkillProposalInterface } from "../../formation-types";
import { useDecideSkill, useRequestSkill, useSkillProposals } from "../../hooks/formation";

const time = (iso: string) => new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));

function Proposal({ roleId, proposal, canEdit }: { roleId: string; proposal: SkillProposalInterface; canEdit: boolean }) {
  const decide = useDecideSkill(roleId);
  const [note, setNote] = useState("");
  const [revising, setRevising] = useState(false);
  const status = PROPOSAL_STATUS_LABEL[proposal.status];
  const busy = decide.isPending;
  const send = (decision: "approved" | "revise" | "rejected") =>
    decide.mutate(
      { proposalId: proposal.id, decision, note },
      {
        onSuccess: () => {
          setNote("");
          setRevising(false);
        },
      },
    );

  return (
    <div className="rounded-2xl border border-line bg-surface/80 p-3.5 space-y-2.5">
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-bold text-ink text-sm flex-1 min-w-0">
          {proposal.code} · {proposal.name || proposal.topic}
        </p>
        <Badge size="sm" variant={status.variant} dot>
          {status.label}
        </Badge>
      </div>
      <p className="text-[11px] text-faint">
        Diminta {proposal.requested_by_name ?? "anggota"} {proposal.via_whatsapp ? "lewat WhatsApp" : "di aplikasi"} · {time(proposal.created_at)}
        {proposal.round_no > 1 ? ` · putaran ${proposal.round_no}` : ""}
        {proposal.decided_by_name && proposal.decided_at ? ` · diputuskan ${proposal.decided_by_name}, ${time(proposal.decided_at)}` : ""}
      </p>
      {proposal.status === "drafting" && <p className="text-xs text-muted">Sedang disusun dari alat yang ada dan, bila perlu, sumber internet…</p>}
      {proposal.status === "failed" && <p className="text-xs text-rose-600">{proposal.error_message}</p>}
      {proposal.steps.length > 0 && proposal.status !== "drafting" && (
        <>
          {proposal.description && <p className="text-xs text-muted leading-relaxed">{proposal.description}</p>}
          <ol className="space-y-1">
            {proposal.steps.map((s, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-ink">
                <span className="w-5 h-5 rounded-lg bg-brand-soft text-brand-strong font-bold text-[10px] flex items-center justify-center shrink-0">{i + 1}</span>
                <span className="pt-0.5 flex-1">{s.text}</span>
                {s.approval && (
                  <Badge size="sm" variant="warning">
                    Persetujuan
                  </Badge>
                )}
              </li>
            ))}
          </ol>
          {proposal.tools.length > 0 && <p className="text-[11px] text-muted">Alat: {proposal.tools.map((t) => t.name).join(", ")}</p>}
          {proposal.sources.length > 0 ? (
            <div className="text-[11px] text-muted space-y-0.5">
              <p className="font-semibold text-ink">Sumber dari internet</p>
              {proposal.sources.map((s) => (
                <a key={s.url} href={s.url} target="_blank" rel="noreferrer noopener" className="block truncate text-brand hover:underline">
                  {s.title} ({s.domain})
                </a>
              ))}
            </div>
          ) : (
            <p className="text-[11px] text-faint">Disusun dari alat yang sudah ada di MBUTI, tanpa sumber internet.</p>
          )}
          {proposal.flags.length > 0 && (
            <div className="rounded-xl bg-amber-50 border border-amber-200 p-2.5 text-[11px] text-amber-800 space-y-0.5">
              <p className="font-semibold">Perlu diperiksa sebelum disimpan</p>
              {proposal.flags.map((f, i) => (
                <p key={i}>
                  “{f.text}” ({f.why})
                </p>
              ))}
            </div>
          )}
        </>
      )}
      {canEdit && proposal.status === "ready" && (
        <div className="space-y-2 pt-1">
          {revising && <Textarea rows={2} placeholder="Apa yang perlu diubah?" value={note} onChange={(e) => setNote(e.target.value)} />}
          <div className="flex flex-wrap gap-2">
            {!revising ? (
              <>
                <Button size="sm" icon={<Icon name="check" size={14} />} loading={busy} onClick={() => send("approved")}>
                  Simpan
                </Button>
                <Button size="sm" variant="secondary" onClick={() => setRevising(true)}>
                  Perbaiki
                </Button>
                <Button size="sm" variant="ghost" loading={busy} onClick={() => send("rejected")}>
                  Tolak
                </Button>
              </>
            ) : (
              <>
                <Button size="sm" loading={busy} disabled={note.trim().length < 5} onClick={() => send("revise")}>
                  Susun ulang
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setRevising(false)}>
                  Batal
                </Button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Cara kerja baru yang disusun AI dan disimpan bila disepakati (PLANNING 0.17). Bisa diminta di sini
 * atau lewat diskusi WhatsApp; kodenya (C001) sama dengan di WhatsApp.
 */
export default function SkillProposals({ roleId, roleName, canEdit }: { roleId: string; roleName: string; canEdit: boolean }) {
  const { Proposals } = useSkillProposals(roleId);
  const request = useRequestSkill(roleId);
  const [topic, setTopic] = useState("");

  return (
    <Card>
      <CardHeader>
        <CardTitle>Cara kerja baru</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-xs text-muted leading-relaxed">
          Minta {roleName} menyusun cara kerja baru. Alat yang sudah ada diutamakan; bila perlu, {roleName} mencari di internet dan menyebut sumbernya. Baru disimpan bila disetujui.
        </p>
        {canEdit && (
          <div className="space-y-2">
            <Textarea rows={2} placeholder="Mis. cara kerja menyusun notulen rapat singkat" value={topic} onChange={(e) => setTopic(e.target.value)} />
            <Button
              size="sm"
              className="w-full"
              icon={<Icon name="sparkles" size={14} />}
              loading={request.isPending}
              disabled={topic.trim().length < 5}
              onClick={() => request.mutate({ topic }, { onSuccess: () => setTopic("") })}
            >
              Minta dibuatkan
            </Button>
          </div>
        )}
        {Proposals.map((p) => (
          <Proposal key={p.id} roleId={roleId} proposal={p} canEdit={canEdit} />
        ))}
      </CardContent>
    </Card>
  );
}
