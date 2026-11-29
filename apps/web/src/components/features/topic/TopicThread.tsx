"use client";

import { MessageCircleQuestion, MessageSquareText } from "lucide-react";
import { useCallback, useId, useState, type FormEvent } from "react";
import { AiLabel } from "@/components/domain/AiLabel";
import { Button } from "@/components/ui/Button";
import { api, ApiError, type NoteOut, type TopicThreadOut } from "@/lib/api";
import { copy } from "@/lib/copy";

interface TopicThreadProps {
  findingId: string;
  /** Tanpa token = mahasiswa; dengan token = dosen lewat tautan (tanpa akun). */
  token?: string;
}

/** Utas memori satu temuan lintas versi: catatan mahasiswa & dosen, peristiwa sistem, penjelasan
 *  AI. Dimuat saat dibuka agar daftar temuan tetap ringan. */
export function TopicThread({ findingId, token }: TopicThreadProps) {
  const t = copy.topic;
  const inputId = useId();
  const [thread, setThread] = useState<TopicThreadOut | null>(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState<"note" | "explain" | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setThread(token ? await api.sharedTopic(token, findingId) : await api.topic(findingId));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    }
  }, [findingId, token]);

  function append(note: NoteOut) {
    setThread((cur) => (cur ? { ...cur, notes: [...cur.notes, note] } : cur));
  }

  async function run(kind: "note" | "explain", call: () => Promise<NoteOut>) {
    setBusy(kind);
    setError(null);
    try {
      append(await call());
      if (kind === "note") setText("");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    const body = text.trim();
    if (!body) return;
    void run("note", () => (token ? api.sharedNote(token, findingId, body) : api.addNote(findingId, body)));
  }

  const notes = thread?.notes ?? [];
  return (
    <details
      className="rounded-lg border border-line bg-background"
      onToggle={(e) => {
        if ((e.currentTarget as HTMLDetailsElement).open && !thread) void load();
      }}
    >
      <summary className="flex min-h-11 cursor-pointer items-center gap-2 px-3 text-sm font-medium">
        <MessageSquareText aria-hidden="true" className="size-4 text-muted" />
        {t.summary(notes.filter((n) => n.kind !== "event").length)}
      </summary>
      <div className="space-y-3 border-t border-line px-3 py-3">
        <p className="text-xs text-muted">{t.hint}</p>
        {!thread && !error ? <p className="text-sm text-muted">{t.loading}</p> : null}
        {thread && notes.length === 0 ? <p className="text-sm text-muted">{t.empty}</p> : null}
        <ol className="space-y-2" aria-live="polite">
          {notes.map((n) =>
            n.kind === "event" ? (
              <li key={n.id} className="text-xs text-muted">
                {n.text}
              </li>
            ) : (
              <li key={n.id} className="rounded-lg border border-line bg-surface p-3">
                <p className="mb-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                  <span className="font-semibold text-foreground">{t.authors[n.author]}</span>
                  {n.version_no ? <span>v{n.version_no}</span> : null}
                  {n.ai_generated ? <AiLabel /> : null}
                </p>
                <p className="whitespace-pre-line text-sm">{n.text}</p>
              </li>
            ),
          )}
        </ol>
        {error ? (
          <p role="alert" className="rounded-lg bg-tone-danger-bg p-2 text-sm text-tone-danger-fg">
            {error}
          </p>
        ) : null}
        <form onSubmit={submit} className="space-y-2">
          <label htmlFor={inputId} className="sr-only">
            {t.placeholder}
          </label>
          <textarea
            id={inputId}
            rows={2}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={t.placeholder}
            className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm"
          />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" variant="secondary" disabled={busy !== null || !text.trim()}>
              {t.add}
            </Button>
            {token ? null : (
              <Button
                variant="secondary"
                disabled={busy !== null}
                onClick={() => void run("explain", () => api.explain(findingId))}
              >
                <MessageCircleQuestion aria-hidden="true" className="size-4" />
                {busy === "explain" ? t.explaining : t.explain}
              </Button>
            )}
          </div>
        </form>
      </div>
    </details>
  );
}
