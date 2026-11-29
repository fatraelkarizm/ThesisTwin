"use client";

import { ClipboardPaste } from "lucide-react";
import { useCallback, useEffect, useId, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { Section } from "@/components/ui/Section";
import { api, ApiError, type FeedbackOut, type OntologyOut, type VersionOut } from "@/lib/api";
import { copy } from "@/lib/copy";

/** Tempel feedback dosen (chat/catatan bimbingan) untuk versi terbaru. Tiap baris dipasangkan ke
 *  bagian proposal; saat revisi diunggah, bagian itu dicek berubah atau belum. */
export function FeedbackPanel({ version, onAdded }: { version: VersionOut; onAdded: () => void }) {
  const f = copy.feedback;
  const id = useId();
  const [items, setItems] = useState<FeedbackOut[]>([]);
  const [labels, setLabels] = useState<Map<string, string>>(new Map());
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    Promise.all([api.feedback(version.id), api.ontology()]).then(
      ([list, ont]: [FeedbackOut[], OntologyOut]) => {
        setItems(list);
        setLabels(new Map(ont.element_types.map((t) => [t.id, t.label])));
      },
      (e: unknown) => setError(e instanceof ApiError ? e.message : String(e)),
    );
  }, [version.id]);
  useEffect(load, [load]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const added = await api.addFeedback(version.id, text);
      setItems((cur) => [...cur, ...added]);
      setText("");
      onAdded();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Section title={f.title(version.version_no)} description={f.description}>
      <form onSubmit={submit} className="space-y-2">
        <label htmlFor={id} className="sr-only">
          {f.placeholder}
        </label>
        <textarea
          id={id}
          rows={4}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={f.placeholder}
          className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm"
        />
        <Button type="submit" variant="secondary" disabled={busy || !text.trim()}>
          <ClipboardPaste aria-hidden="true" className="size-4" />
          {busy ? f.saving : f.save}
        </Button>
      </form>
      {error ? (
        <p role="alert" className="mt-2 rounded-lg bg-tone-danger-bg p-2 text-sm text-tone-danger-fg">
          {error}
        </p>
      ) : null}
      {items.length ? (
        <ul className="mt-3 space-y-2">
          {items.map((it) => (
            <li key={it.id} className="rounded-lg border border-line bg-surface p-3 text-sm">
              <p>“{it.text}”</p>
              <p className={`mt-1 text-xs ${it.anchor_type ? "text-brand-strong" : "text-tone-warning-fg"}`}>
                {it.anchor_type
                  ? f.anchored(labels.get(it.anchor_type) ?? it.anchor_type, it.anchor_text ?? "")
                  : f.unanchored}
              </p>
            </li>
          ))}
        </ul>
      ) : null}
    </Section>
  );
}
