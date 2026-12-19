"use client";

import Link from "next/link";
import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Badge, Button, Card, EmptyState, PageHeader, SkeletonCard } from "../../_components/ui";
import { Icon } from "../../_components/admin-icons";
import { fieldClasses } from "../../_components/ui/field";
import { useDecideProposal, useResponseMessages, useSendMessage, useSendSkill } from "./hooks/crud";
import type { ManagerMessage, ManagerProposal } from "./types";

const EXAMPLES = [
  "Tugas apa yang sedang berjalan?",
  "Siapa yang bisa membuat surat?",
  "Buatkan caption untuk acara besok",
  "Setiap hari kerja jam 8, buatkan caption",
];

/** Banyaknya pesan yang dimuat sekali tarik */
const PAGE = 30;

const STATUS = {
  done: "Tugas dibuat",
  cancelled: "Tidak dipakai",
  failed: "Gagal dibuat",
} as const;

const ROUTINE = {
  create: { heading: "Usulan tugas rutin baru", done: "Tugas rutin dibuat" },
  change: { heading: "Usulan perubahan tugas rutin", done: "Tugas rutin diubah" },
  pause: { heading: "Usulan menghentikan sementara", done: "Tugas rutin dihentikan" },
  resume: { heading: "Usulan melanjutkan", done: "Tugas rutin dilanjutkan" },
  cancel: { heading: "Usulan membatalkan tugas rutin", done: "Tugas rutin dibatalkan" },
} as const;

export default function ManajerPage() {
  const [limit, setLimit] = useState(PAGE);
  const { List, hasMore, loadingOlder, isLoading, isError, error, refetch } = useResponseMessages(limit);
  const send = useSendMessage(limit);
  const decide = useDecideProposal(limit);
  const skill = useSendSkill(limit);
  const file = useRef<HTMLInputElement>(null);
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const sending = send.isPending ? send.variables.text : null;
  const busy = send.isPending || decide.isPending || skill.isPending;
  const failure = send.error ?? decide.error ?? skill.error;

  const box = useRef<HTMLDivElement>(null);
  /** Jarak ke dasar saat pesan lama diminta, agar posisi baca tidak melompat */
  const fromBottom = useRef<number | null>(null);
  const newest = List.at(-1)?.id;
  const oldest = List[0]?.id;

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [newest, sending]);

  useLayoutEffect(() => {
    if (fromBottom.current === null || !box.current || loadingOlder) return;
    box.current.scrollTop = box.current.scrollHeight - fromBottom.current;
    fromBottom.current = null;
  }, [oldest, loadingOlder]);

  const older = () => {
    if (!hasMore || loadingOlder || !box.current) return;
    fromBottom.current = box.current.scrollHeight - box.current.scrollTop;
    setLimit((value) => value + PAGE);
  };

  const submit = (value: string) => {
    const message = value.trim();
    if (!message || busy) return;
    setText("");
    decide.reset();
    send.mutate({ text: message }, { onError: () => setText(message) });
  };

  // Teks yang sedang ditulis ikut sebagai keterangan, mis. nama role yang dimaksud
  const attach = async (chosen: File | undefined) => {
    if (file.current) file.current.value = "";
    if (!chosen || busy) return;
    decide.reset();
    send.reset();
    skill.mutate(
      { filename: chosen.name, content: await chosen.text(), note: text.trim().slice(0, 500) },
      { onSuccess: () => setText("") }
    );
  };

  return (
    <div className="space-y-4">
      <PageHeader title="Manajer" description="Cukup bicara. Manajer mencari siapa yang bertugas; tugas baru jalan sesudah Anda setuju." />

      {isLoading ? (
        <SkeletonCard className="h-64" />
      ) : isError ? (
        <Card>
          <EmptyState
            icon={<Icon name="chat" size={26} />}
            title="Percakapan gagal dimuat"
            description={error instanceof Error ? error.message : undefined}
            action={<Button variant="outline" onClick={() => refetch()}>Coba lagi</Button>}
          />
        </Card>
      ) : (
        <Card className="p-4 sm:p-5">
          <div
            ref={box}
            onScroll={(event) => {
              if (event.currentTarget.scrollTop < 40) older();
            }}
            className="flex flex-col gap-3 h-[55vh] overflow-y-auto p-1"
            aria-live="polite"
          >
            {hasMore && (
              <Button variant="outline" size="sm" className="self-center shrink-0" loading={loadingOlder} onClick={older}>
                Lihat pesan sebelumnya
              </Button>
            )}
            {List.length === 0 && !sending && (
              <div className="m-auto flex flex-col items-center gap-3 text-center">
                <p className="text-sm text-muted">Belum ada percakapan. Coba salah satu:</p>
                <div className="flex flex-wrap justify-center gap-2">
                  {EXAMPLES.map((example) => (
                    <Button key={example} variant="outline" size="sm" onClick={() => submit(example)}>
                      {example}
                    </Button>
                  ))}
                </div>
              </div>
            )}
            {List.map((message, index) => (
              <React.Fragment key={message.id}>
                {dayOf(message.created_at) !== dayOf(List[index - 1]?.created_at) && (
                  <p className="self-center rounded-full bg-brand-soft px-3 py-1 text-[11px] font-semibold text-muted">
                    {dayOf(message.created_at)}
                  </p>
                )}
                <Bubble
                  message={message}
                  busy={busy}
                  onDecide={(action) => decide.mutate({ id: message.id, action })}
                  onChoose={submit}
                />
              </React.Fragment>
            ))}
            {sending && (
              <>
                <p className="self-end max-w-[85%] rounded-2xl bg-brand text-white px-4 py-2.5 text-sm whitespace-pre-wrap break-words">{sending}</p>
                <p className="self-start rounded-2xl bg-brand-soft text-muted px-4 py-2.5 text-sm animate-pulse">Manajer sedang membaca…</p>
              </>
            )}
            <div ref={end} />
          </div>

          {failure && (
            <p role="alert" className="mt-2 text-sm text-rose-600">
              {failure.message}
            </p>
          )}

          <form
            className="mt-3 flex items-end gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              submit(text);
            }}
          >
            <textarea
              aria-label="Pesan untuk manajer"
              placeholder="Tulis pesan…"
              rows={2}
              maxLength={2000}
              value={text}
              onChange={(event) => setText(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  submit(text);
                }
              }}
              className={`${fieldClasses(false)} p-3 resize-none`}
            />
            <input ref={file} type="file" accept=".md" className="hidden" onChange={(event) => attach(event.target.files?.[0])} />
            <Button type="button" variant="outline" loading={skill.isPending} disabled={busy} onClick={() => file.current?.click()}>
              Skill .md
            </Button>
            <Button type="submit" loading={send.isPending} disabled={!text.trim() || busy}>
              Kirim
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
}

/** "23.59.24"; tanggalnya ada di pembatas hari */
function sentAt(value: string) {
  return new Date(value).toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

/** "Hari ini", "Kemarin", atau "12 Des 2026" */
function dayOf(value?: string) {
  if (!value) return "";
  const at = new Date(value);
  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  if (at.toDateString() === new Date().toDateString()) return "Hari ini";
  if (at.toDateString() === yesterday.toDateString()) return "Kemarin";
  return at.toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" });
}

interface BubbleProps {
  message: ManagerMessage;
  busy: boolean;
  onDecide: (action: "setujui" | "batal") => void;
  onChoose: (label: string) => void;
}

function Bubble({ message, busy, onDecide, onChoose }: BubbleProps) {
  const mine = message.direction === "in";
  const proposal = message.proposal;
  const routine = proposal?.routine;
  return (
    <div className={`flex flex-col gap-2 max-w-[85%] ${mine ? "self-end items-end" : "self-start items-start"}`}>
      <p className={`rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap break-words ${mine ? "bg-brand text-white" : "bg-brand-soft text-ink"}`}>
        {message.body}
        {message.link && (
          <Link href={message.link} className="block text-brand underline">
            {message.link_label}
          </Link>
        )}
      </p>
      <time dateTime={message.created_at} className="-mt-1 px-1 text-[11px] text-muted tabular-nums">
        {sentAt(message.created_at)}
      </time>
      {proposal?.kind === "choice" && (
        <Choices proposal={proposal} busy={busy} onChoose={onChoose} onCancel={() => onDecide("batal")} />
      )}
      {proposal && proposal.kind !== "choice" && (
        <div className="w-full rounded-2xl border border-brand/25 bg-surface p-4 space-y-2">
          <p className="text-xs font-semibold text-muted">
            {proposal.kind === "merge"
              ? "Usulan gabung role"
              : proposal.kind === "skill"
              ? `Usulan skill untuk ${proposal.agent_name} · ${proposal.agent_title}`
              : routine
              ? `${ROUTINE[routine.action].heading} · ${proposal.steps?.length ? proposal.flow_name : proposal.agent_name}`
              : proposal.steps?.length
                ? `Usulan alur: ${proposal.flow_name}`
                : `Usulan tugas untuk ${proposal.agent_name} · ${proposal.agent_title}`}
          </p>
          <p className="text-sm font-bold text-ink">{proposal.title}</p>
          {proposal.brief && (
            <p className={`text-sm text-muted whitespace-pre-wrap break-words ${proposal.kind === "skill" ? "max-h-72 overflow-auto" : ""}`}>{proposal.brief}</p>
          )}
          {proposal.notes?.map((note) => (
            <p key={note} className="text-xs text-amber-700">
              Periksa: {note}
            </p>
          ))}
          {proposal.steps?.length > 0 && <FlowSteps proposal={proposal} />}
          {proposal.inputs?.length > 0 && (
            <dl className="text-sm space-y-1">
              {proposal.inputs.map((input) => (
                <div key={input.key}>
                  <dt className="inline font-semibold text-ink">{input.label}: </dt>
                  <dd className="inline text-muted break-words">{input.value}</dd>
                </div>
              ))}
            </dl>
          )}
          {routine && (
            <div className="text-sm space-y-1">
              <p className="text-ink">
                <span className="font-semibold">Jadwal: </span>
                {routine.rule_text}
              </p>
              {routine.next.length > 0 && <p className="text-muted">Berikutnya: {routine.next.join(", ")}</p>}
              {routine.notes.map((note) => (
                <p key={note} className="text-muted">
                  Catatan: {note}
                </p>
              ))}
              {routine.permission && proposal.status === "pending" && (
                <p className="rounded-xl bg-brand-soft/60 px-3 py-2 text-ink">{routine.permission}</p>
              )}
            </div>
          )}
          {proposal.app_name && <Badge variant="accent">Dikerjakan di aplikasi: {proposal.app_name}</Badge>}
          {proposal.status === "pending" ? (
            <div className="flex gap-2 pt-1">
              <Button size="sm" disabled={busy} onClick={() => onDecide("setujui")}>
                Setujui
              </Button>
              <Button size="sm" variant="outline" disabled={busy} onClick={() => onDecide("batal")}>
                Batal
              </Button>
            </div>
          ) : (
            <p className="text-xs font-semibold text-muted">
              {routine && proposal.status === "done"
                ? ROUTINE[routine.action].done
                : proposal.kind === "merge" && proposal.status !== "cancelled"
                  ? proposal.status === "done"
                    ? "Role digabung"
                    : "Gagal digabung"
                  : proposal.kind === "skill" && proposal.status !== "cancelled"
                  ? proposal.status === "done"
                    ? "Skill dipasang"
                    : "Gagal dipasang"
                  : STATUS[proposal.status]}
              {proposal.status === "done" && routine?.schedule_id && (
                <>
                  {" · "}
                  <Link href={`/admin/tugas/rutin/${routine.schedule_id}`} className="text-brand underline">
                    Lihat tugas rutin
                  </Link>
                </>
              )}
              {proposal.task_id && (
                <>
                  {" · "}
                  <Link href={`/admin/tugas/${proposal.task_id}`} className="text-brand underline">
                    Lihat tugas
                  </Link>
                </>
              )}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function Choices({ proposal, busy, onChoose, onCancel }: { proposal: ManagerProposal; busy: boolean; onChoose: (label: string) => void; onCancel: () => void }) {
  const pending = proposal.status === "pending";
  return (
    <div className="w-full rounded-2xl border border-brand/25 bg-surface p-4 space-y-2">
      <p className="text-xs font-semibold text-muted">{pending ? "Pilih salah satu, atau tulis yang Anda inginkan" : "Pilihan yang ditawarkan"}</p>
      {proposal.options?.map((option) => (
        <div key={option.label} className="flex flex-col items-start gap-1">
          <Button size="sm" variant="outline" disabled={busy || !pending} onClick={() => onChoose(option.label)}>
            {option.label}
          </Button>
          {option.description && <p className="text-sm text-muted">{option.description}</p>}
        </div>
      ))}
      {pending && (
        <Button size="sm" variant="outline" disabled={busy} onClick={onCancel}>
          Tidak jadi
        </Button>
      )}
    </div>
  );
}

function FlowSteps({ proposal }: { proposal: ManagerProposal }) {
  const fresh = new Map(proposal.new_roles.map((role) => [role.name, role]));
  const pending = proposal.status === "pending";
  return (
    <ol className="space-y-2 text-sm">
      {proposal.steps.map((step, index) => {
        const role = fresh.get(step.name);
        return (
          <li key={step.name} className="rounded-xl bg-brand-soft/60 px-3 py-2">
            <p className="text-ink">
              <span className="font-semibold">
                {index + 1}. {step.name}
              </span>{" "}
              · {step.title} · {step.action === "review" ? "memeriksa" : "mengerjakan"}
              {role && pending && (
                <span className="ml-2">
                  <Badge variant="accent">Role baru</Badge>
                </span>
              )}
            </p>
            {role && (
              <details className="text-muted">
                <summary className="cursor-pointer text-xs font-semibold">Tujuan dan cara kerja</summary>
                <p className="mt-1">{role.goal}</p>
                <p className="mt-1 whitespace-pre-wrap break-words">{role.instructions}</p>
              </details>
            )}
          </li>
        );
      })}
      {proposal.final_approval && <li className="px-3 text-muted">{proposal.steps.length + 1}. Anda menyetujui hasil akhirnya</li>}
    </ol>
  );
}
