"use client";

import React, { useState } from "react";
import { confirmAlert } from "@/lib/show_swall";
import { Badge, Button, Card, CardHeader, CardTitle, Textarea } from "../../../_components/ui";
import { useDeleteNote, useResponseNotes, useUpdateNote } from "../hooks/crud";
import type { AppNote } from "../types";
import { formatDateTime } from "./FlowParts";

function NoteRow({ note }: { note: AppNote }) {
  const update = useUpdateNote();
  const remove = useDeleteNote();
  const [draft, setDraft] = useState<string | null>(null);

  return (
    <li className="space-y-2 px-6 py-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge size="sm" variant={note.kind === "button" ? "accent" : "info"}>
          {note.kind === "button" ? "Fungsi tombol" : "Cara pakai"}
        </Badge>
        <span className="text-[11px] text-faint">
          {note.account_name} · dijawab {note.answered_by_name} · {formatDateTime(note.updated_at)}
        </span>
      </div>
      {draft === null ? (
        <p className="text-sm text-ink whitespace-pre-line break-words">{note.text}</p>
      ) : (
        <Textarea aria-label="Isi catatan" rows={3} maxLength={1000} value={draft} onChange={(e) => setDraft(e.target.value)} />
      )}
      <div className="flex flex-wrap justify-end gap-2">
        {draft === null ? (
          <>
            {note.kind === "how" && (
              <Button size="sm" variant="ghost" onClick={() => setDraft(note.text)}>
                Ubah
              </Button>
            )}
            <Button
              size="sm"
              variant="ghost"
              loading={remove.isPending}
              onClick={async () => {
                if (await confirmAlert("Hapus catatan ini?", "Role akan bertanya lagi bila menemui hal yang sama.", "Ya, hapus")) remove.mutate(note.id);
              }}
            >
              Hapus
            </Button>
          </>
        ) : (
          <>
            <Button size="sm" variant="ghost" onClick={() => setDraft(null)}>
              Batal
            </Button>
            <Button size="sm" loading={update.isPending} disabled={draft.trim().length < 5} onClick={() => update.mutate({ id: note.id, text: draft.trim() }, { onSuccess: () => setDraft(null) })}>
              Simpan
            </Button>
          </>
        )}
      </div>
    </li>
  );
}

/** Catatan aplikasi: yang dipelajari role dari jawaban pemiliknya (E4e). */
export default function AppNotes({ roleId, roleName, enabled }: { roleId: string; roleName: string; enabled: boolean }) {
  const { Notes } = useResponseNotes(roleId, enabled);
  if (!enabled || !Notes) return null;

  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle>Catatan aplikasi</CardTitle>
          <p className="text-xs text-muted mt-0.5">Cara memakai aplikasi yang diingat {roleName}. Catatan bukan izin: kirim dan hapus tetap menunggu persetujuan.</p>
        </div>
      </CardHeader>
      {Notes.length === 0 ? (
        <p className="px-6 py-5 text-sm text-muted">Belum ada catatan. Catatan muncul sesudah Anda menjawab pertanyaan {roleName}.</p>
      ) : (
        <ul className="divide-y divide-line/70">
          {Notes.map((n) => (
            <NoteRow key={n.id} note={n} />
          ))}
        </ul>
      )}
    </Card>
  );
}
