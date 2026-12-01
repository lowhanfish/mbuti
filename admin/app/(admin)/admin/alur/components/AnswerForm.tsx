"use client";

import React, { useState } from "react";
import { Button, Textarea } from "../../../_components/ui";
import { useAnswerRun } from "../hooks/crud";
import type { RunChoice } from "../types";

/** Jawaban atas pertanyaan role: pilih nomor, "bukan semuanya", atau tulis arahan (E4e). */
export default function AnswerForm({ runId, kind, choices }: { runId: string; kind: "question" | "button"; choices: RunChoice[] }) {
  const answer = useAnswerRun(runId);
  const [text, setText] = useState("");
  const busy = answer.isPending;

  return (
    <div className="space-y-3">
      {choices.length > 0 && (
        <ul className="grid gap-2" aria-label="Pilihan jawaban">
          {choices.map((c) => (
            <li key={c.no}>
              <button
                type="button"
                disabled={busy}
                onClick={() => answer.mutate({ choice: c.no, text: "" })}
                className="flex w-full items-start gap-3 rounded-2xl border border-line bg-surface px-3 py-2.5 text-left text-sm text-ink hover:border-brand hover:bg-brand-soft/40 cursor-pointer disabled:opacity-60"
              >
                <span className="flex h-6 min-w-6 items-center justify-center rounded-full bg-brand text-xs font-bold text-white">{c.no}</span>
                <span className="break-words whitespace-pre-line">{c.label}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {kind === "question" && (
        <form
          className="space-y-2"
          onSubmit={(event) => {
            event.preventDefault();
            if (text.trim()) answer.mutate({ choice: null, text: text.trim() });
          }}
        >
          <Textarea aria-label="Arahan tertulis" rows={2} maxLength={500} placeholder="Atau tulis arahan Anda" value={text} onChange={(e) => setText(e.target.value)} />
          <div className="flex flex-wrap justify-end gap-2">
            {choices.length > 0 && (
              <Button type="button" variant="outline" disabled={busy} onClick={() => answer.mutate({ choice: null, text: "" })}>
                Bukan semuanya
              </Button>
            )}
            <Button type="submit" loading={busy} disabled={!text.trim()}>
              Kirim arahan
            </Button>
          </div>
        </form>
      )}
      {kind === "button" && <p className="text-[11px] text-faint">Jawaban diingat untuk tombol ini dan bisa dihapus di tab Alur aplikasi pada role.</p>}
    </div>
  );
}
