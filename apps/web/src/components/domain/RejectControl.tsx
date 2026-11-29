"use client";

import { useId, useState } from "react";
import { Button } from "@/components/ui/Button";
import { copy } from "@/lib/copy";

interface RejectControlProps {
  onReject: (note?: string) => void;
  /** Nama aksesibel tombol, mis. "Tolak: Metode Penelitian" di kartu kelompok. */
  label?: string;
}

/** Tombol Tolak yang membuka kolom alasan opsional. Alasan masuk memori topik di server. */
export function RejectControl({ onReject, label }: RejectControlProps) {
  const t = copy.topic;
  const id = useId();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");

  if (!open) {
    return (
      <Button variant="secondary" onClick={() => setOpen(true)} aria-label={label}>
        {copy.reject}
      </Button>
    );
  }
  return (
    <div className="w-full space-y-2 rounded-lg border border-line bg-background p-3">
      <label htmlFor={id} className="block text-sm font-medium">
        {t.rejectReason}
      </label>
      <textarea
        id={id}
        rows={2}
        autoFocus
        value={note}
        onChange={(e) => setNote(e.target.value)}
        className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm"
      />
      <p className="text-xs text-muted">{t.rejectHint}</p>
      <div className="flex gap-2">
        <Button onClick={() => onReject(note.trim() || undefined)}>{t.rejectConfirm}</Button>
        <Button variant="secondary" onClick={() => setOpen(false)}>
          {t.cancel}
        </Button>
      </div>
    </div>
  );
}
