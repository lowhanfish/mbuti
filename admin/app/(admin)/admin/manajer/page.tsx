"use client";

import Link from "next/link";
import React, { useEffect, useRef, useState } from "react";
import { Badge, Button, Card, EmptyState, PageHeader, SkeletonCard } from "../../_components/ui";
import { Icon } from "../../_components/admin-icons";
import { fieldClasses } from "../../_components/ui/field";
import { useDecideProposal, useResponseMessages, useSendMessage } from "./hooks/crud";
import type { ManagerMessage, ManagerProposal } from "./types";

const EXAMPLES = ["Tugas apa yang sedang berjalan?", "Siapa yang bisa membuat surat?", "Buatkan caption untuk acara besok"];

const STATUS = {
  done: "Tugas dibuat",
  cancelled: "Tidak dipakai",
  failed: "Gagal dibuat",
} as const;

export default function ManajerPage() {
  const { List, isLoading, isError, error, refetch } = useResponseMessages();
  const send = useSendMessage();
  const decide = useDecideProposal();
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const sending = send.isPending ? send.variables.text : null;
  const busy = send.isPending || decide.isPending;
  const failure = send.error ?? decide.error;

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [List.length, sending]);

  const submit = (value: string) => {
    const message = value.trim();
    if (!message || busy) return;
    setText("");
    decide.reset();
    send.mutate({ text: message }, { onError: () => setText(message) });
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
          <div className="flex flex-col gap-3 h-[55vh] overflow-y-auto p-1" aria-live="polite">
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
            {List.map((message) => (
              <Bubble key={message.id} message={message} busy={busy} onDecide={(action) => decide.mutate({ id: message.id, action })} />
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
            <Button type="submit" loading={send.isPending} disabled={!text.trim() || busy}>
              Kirim
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
}

function Bubble({ message, busy, onDecide }: { message: ManagerMessage; busy: boolean; onDecide: (action: "setujui" | "batal") => void }) {
  const mine = message.direction === "in";
  const proposal = message.proposal;
  return (
    <div className={`flex flex-col gap-2 max-w-[85%] ${mine ? "self-end items-end" : "self-start items-start"}`}>
      <p className={`rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap break-words ${mine ? "bg-brand text-white" : "bg-brand-soft text-ink"}`}>
        {message.body}
      </p>
      {proposal && (
        <div className="w-full rounded-2xl border border-brand/25 bg-surface p-4 space-y-2">
          <p className="text-xs font-semibold text-muted">
            {proposal.steps?.length ? `Usulan alur: ${proposal.flow_name}` : `Usulan tugas untuk ${proposal.agent_name} · ${proposal.agent_title}`}
          </p>
          <p className="text-sm font-bold text-ink">{proposal.title}</p>
          {proposal.brief && <p className="text-sm text-muted whitespace-pre-wrap break-words">{proposal.brief}</p>}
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
              {STATUS[proposal.status]}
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
