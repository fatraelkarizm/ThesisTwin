"use client";

import { Eye, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { BriefDocument } from "@/components/domain/BriefDocument";
import { Button } from "@/components/ui/Button";
import { Section } from "@/components/ui/Section";
import {
  api,
  ApiError,
  toFinding,
  type BriefOut,
  type CommentStatusOut,
  type ElementType,
  type StressQuestionOut,
} from "@/lib/api";
import { copy } from "@/lib/copy";
import type { Finding } from "@/types/domain";
import { AddElementForm } from "./ElementsPanel";
import { TopicThread } from "@/components/features/topic/TopicThread";
import { FindingGroup, groupFindings, isOpen } from "./FindingGroup";
import { ProjectPage, type ProjectContext } from "./ProjectPage";
import { ElementCard, ImpactPanel, numberElements, ResearchMap, TypePanel } from "./ResearchMap";
import { FeedbackPanel } from "./FeedbackPanel";
import { CommentsPanel, SharePanel } from "./SidePanels";
import { StressPanel } from "./StressPanel";

const message = (e: unknown) => (e instanceof ApiError ? e.message : String(e));

function ErrorNote({ error }: { error: string | null }) {
  return error ? (
    <p role="alert" className="rounded-lg bg-tone-danger-bg p-3 text-sm text-tone-danger-fg">
      {error}
    </p>
  ) : null;
}

/** Muat data untuk versi terpilih; dimuat ulang saat versi berganti. */
function useVersionData<T>(versionId: string, load: (id: string) => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(() => {
    load(versionId).then(setData, (e: unknown) => setError(message(e)));
  }, [versionId, load]);
  useEffect(refresh, [refresh]);
  return { data, setData, error, setError, refresh };
}

// ---- 1. Isi proposal ----------------------------------------------------------------------

const loadProposal = (id: string) =>
  Promise.all([api.elements(id), api.graph(id), api.ontology(), api.pageNotes(id)]);

export function ProposalView({ version, unit, reload }: ProjectContext) {
  const w = copy.workspace;
  const { data, setData, error, setError } = useVersionData(version.id, loadProposal);
  const [picked, setPicked] = useState<ElementType | null>(null);
  const [simulating, setSimulating] = useState(false);
  const [reading, setReading] = useState(false);
  const [readNote, setReadNote] = useState<string | null>(null);
  if (!data) return <ErrorNote error={error} />;

  const [elements, graph, ontology, notes] = data;
  const numbered = numberElements(elements, ontology);
  const types = new Map(ontology.element_types.map((t) => [t.id, t]));
  const filled = ontology.map.filter((t) => elements.some((e) => e.type === t));
  const selected = picked ?? filled[0] ?? ontology.map[0];
  const pages = [...new Set(elements.map((e) => e.page))].sort((a, b) => a - b);
  // Pasangan per butir (mis. R1 ↔ T1) dari relasi berjenis "item" di ontologi.
  const codeOf = new Map(numbered.map((n) => [n.el.id, n.code]));
  const itemRelations = ontology.relations.filter((r) => r.granularity === "item");
  const pairsOf = (el: (typeof elements)[number]): string[] | undefined => {
    const rels = itemRelations.filter((r) => r.source === el.type || r.target === el.type);
    if (!rels.length) return undefined;
    const types = new Set(rels.map((r) => r.type));
    return graph.edges
      .filter((e) => types.has(e.type) && (e.src === el.id || e.dst === el.id))
      .map((e) => codeOf.get(e.src === el.id ? e.dst : e.src) ?? "?");
  };
  const where = unit === "section" ? w.form.section : w.form.page;

  async function add(body: { type: ElementType; content: string; quote: string; page: number }) {
    try {
      const el = await api.addElement(version.id, body);
      setData([[...elements, el], await api.graph(version.id), ontology, notes]);
      setError(null);
    } catch (e) {
      setError(message(e));
    }
  }

  async function reread() {
    setReading(true);
    try {
      const r = await api.reextract(version.id);
      setData([await api.elements(version.id), await api.graph(version.id), ontology, notes]);
      setReadNote(w.reextractDone(r.added));
      if (r.ai_pending) reload(); // tampilkan status "AI sedang membaca" dan pantau sampai selesai
      setError(null);
    } catch (e) {
      setError(message(e));
    } finally {
      setReading(false);
    }
  }

  const stats = [
    { label: w.stats.elements, value: String(elements.length) },
    { label: w.stats.verified, value: `${elements.filter((e) => e.verified).length} / ${elements.length}` },
    {
      label: w.stats.typesFilled,
      value: `${filled.length} / ${ontology.map.length}`,
      warn: filled.length < ontology.map.length,
    },
    { label: unit === "section" ? w.stats.sections : w.stats.pages, value: pages.join(", ") || "–" },
  ];

  return (
    <>
      <ErrorNote error={error} />
      {notes.no_text.length || notes.math_heavy.length ? (
        <ul className="space-y-1.5 rounded-lg bg-tone-warning-bg p-3 text-sm text-tone-warning-fg">
          {notes.no_text.length ? <li>{w.noText(where, notes.no_text.join(", "))}</li> : null}
          {notes.math_heavy.length ? <li>{w.mathHeavy(where, notes.math_heavy.join(", "))}</li> : null}
        </ul>
      ) : null}
      <dl className="grid grid-cols-2 divide-line rounded-card border border-line bg-surface lg:grid-cols-4 lg:divide-x">
        {stats.map((s) => (
          <div key={s.label} className="px-4 py-3">
            <dt className="text-xs text-muted">{s.label}</dt>
            <dd className={`mt-1 truncate text-2xl font-semibold tabular-nums ${s.warn ? "text-tone-warning-fg" : ""}`}>
              {s.value}
            </dd>
          </div>
        ))}
      </dl>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
        <ResearchMap
          ontology={ontology}
          numbered={numbered}
          gaps={graph.gaps}
          selected={selected}
          onSelect={setPicked}
          simulating={simulating}
          onToggleSimulate={() => setSimulating((on) => !on)}
          affected={new Set((ontology.impact[selected] ?? []).map((c) => c.affected))}
        />
        {simulating ? (
          <ImpactPanel ontology={ontology} changed={selected} numbered={numbered} />
        ) : (
          <TypePanel
            info={types.get(selected)}
            items={numbered.filter((n) => n.el.type === selected)}
            where={where}
          />
        )}
      </div>

      <section aria-labelledby="elements-title" className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="elements-title" className="text-lg font-semibold">
              {w.cardsTitle}
            </h2>
            <p className="text-xs text-muted" role="status">
              {readNote ?? w.reextractHint}
            </p>
          </div>
          <Button variant="secondary" onClick={reread} disabled={reading}>
            <RefreshCw aria-hidden="true" className={`size-4 ${reading ? "animate-spin" : ""}`} />
            {reading ? w.reextracting : w.reextract}
          </Button>
        </div>
        {numbered.length ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {numbered.map((n) => (
              <ElementCard
                key={n.el.id}
                item={n}
                info={types.get(n.el.type)}
                where={where}
                pairs={pairsOf(n.el)}
              />
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted">{w.noElements}</p>
        )}
        <AddElementForm
          unit={unit}
          types={ontology.element_types.map((t) => ({ id: t.id, label: t.label }))}
          onAdd={add}
        />
      </section>
    </>
  );
}

// ---- 2. Cek konsistensi -------------------------------------------------------------------

type Filter = "open" | "high" | "reviewed" | "all";

export function FindingsView({ version, unit }: ProjectContext) {
  const w = copy.workspace;
  const { data, setData, error, setError } = useVersionData(version.id, api.findings);
  const [checking, setChecking] = useState(false);
  const [filter, setFilter] = useState<Filter>("open");
  const findings = (data ?? []).map((f) => toFinding(f, unit));
  const subsets: Record<Filter, Finding[]> = {
    open: findings.filter(isOpen),
    high: findings.filter((f) => isOpen(f) && f.priority === "high"),
    reviewed: findings.filter((f) => !isOpen(f)),
    all: findings,
  };
  const groups = groupFindings(subsets[filter]);

  async function runCheck() {
    setChecking(true);
    try {
      setData(await api.check(version.id));
    } catch (e) {
      setError(message(e));
    } finally {
      setChecking(false);
    }
  }

  async function decide(id: string, target: "student_confirmed" | "rejected", note?: string) {
    try {
      const updated = await api.setStatus(id, target, note);
      setData((data ?? []).map((f) => (f.id === id ? updated : f)));
    } catch (e) {
      setError(message(e));
    }
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label={w.filterLabel} className="flex flex-wrap gap-1.5">
          {(Object.keys(w.filters) as Filter[]).map((k) => (
            <button
              key={k}
              type="button"
              aria-pressed={filter === k}
              onClick={() => setFilter(k)}
              className={`inline-flex min-h-11 items-center gap-1.5 rounded-full border px-3.5 text-sm ${
                filter === k ? "border-brand bg-brand-soft font-medium text-brand-strong" : "border-line hover:bg-surface-muted"
              }`}
            >
              {w.filters[k]}
              <span className="tabular-nums text-muted">{subsets[k].length}</span>
            </button>
          ))}
        </div>
        <Button variant="secondary" onClick={runCheck} disabled={checking}>
          <RefreshCw aria-hidden="true" className="size-4" />
          {checking ? w.running : w.runCheck}
        </Button>
      </div>
      <ErrorNote error={error} />
      {groups.length === 0 ? (
        <p className="rounded-card border border-dashed border-line p-6 text-center text-sm text-muted">
          {filter === "open" ? w.noneToReview : w.noneInFilter}
        </p>
      ) : (
        <ul className="space-y-3">
          {groups.map((g) => (
            <li key={g.ruleId}>
              <FindingGroup
                group={g}
                onConfirm={(id) => decide(id, "student_confirmed")}
                onReject={(id, note) => decide(id, "rejected", note)}
                renderThread={(id) => <TopicThread findingId={id} />}
              />
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

// ---- 3. Defense Stress-Test ---------------------------------------------------------------

export function StressView({ version }: ProjectContext) {
  const { data, setData, error, setError } = useVersionData(version.id, api.getStressTest);
  const questions: StressQuestionOut[] = data ?? [];
  return (
    <>
      <ErrorNote error={error} />
      <StressPanel
        questions={questions}
        onGenerate={async (regenerate) => {
          try {
            setData(await api.stressTest(version.id, regenerate));
          } catch (e) {
            setError(message(e));
          }
        }}
        onAnswer={async (id, text) => {
          try {
            const updated = await api.answer(id, text);
            setData(questions.map((q) => (q.id === id ? updated : q)));
          } catch (e) {
            setError(message(e));
          }
        }}
      />
    </>
  );
}

// ---- 4. Riwayat versi ---------------------------------------------------------------------

export function VersionsView({ project, versions }: ProjectContext) {
  const w = copy.workspace;
  const [brief, setBrief] = useState<BriefOut | null>(null);
  const [comments, setComments] = useState<CommentStatusOut[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    Promise.all([api.brief(project.id), api.comments(project.id)]).then(
      ([b, c]) => {
        setBrief(b);
        setComments(c);
      },
      (e: unknown) => setError(message(e)),
    );
  }, [project.id]);
  useEffect(load, [load]);

  async function review(commentId: string, addressed: boolean) {
    const previous = versions.at(-2);
    if (!previous) return;
    try {
      await api.reviewComment(previous.id, commentId, addressed);
      load();
    } catch (e) {
      setError(message(e));
    }
  }

  return (
    <>
      <ErrorNote error={error} />
      <Section title={w.versionsListTitle}>
        <ol className="divide-y divide-line rounded-card border border-line">
          {[...versions].reverse().map((v) => (
            <li key={v.id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
              <span className="rounded-md bg-brand-soft px-2 py-0.5 text-xs font-semibold text-brand-strong">
                v{v.version_no}
              </span>
              <span className="min-w-0 flex-1 truncate">{v.filename}</span>
              <span className="text-xs text-muted">
                {new Date(v.uploaded_at).toLocaleString("id-ID", { dateStyle: "medium", timeStyle: "short" })}
              </span>
            </li>
          ))}
        </ol>
      </Section>
      {versions.length < 2 ? (
        <p className="rounded-card border border-dashed border-line p-4 text-sm text-muted">{w.singleVersion}</p>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <Section title={w.changesTitle} description={w.changesDescription}>
            {brief?.changes.length ? (
              <ul className="space-y-1.5 text-sm">
                {brief.changes.map((c) => (
                  <li key={c} className="rounded-lg border border-line px-3 py-2">
                    {c}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted">{copy.supervisor.noChanges}</p>
            )}
          </Section>
          <Section title={w.impactsTitle} description={w.impactsDescription}>
            {brief?.impacts.length ? (
              <ul className="space-y-1.5 text-sm">
                {brief.impacts.map((c) => (
                  <li key={c} className="rounded-lg border border-tone-warning-bg bg-surface px-3 py-2">
                    {c}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted">{w.noImpacts}</p>
            )}
          </Section>
        </div>
      )}
      <CommentsPanel comments={comments} onReview={review} />
      {versions.at(-1) ? <FeedbackPanel version={versions.at(-1)!} onAdded={load} /> : null}
    </>
  );
}

// ---- 5. Supervision Brief -----------------------------------------------------------------

export function BriefView({ project, versions }: ProjectContext) {
  const w = copy.workspace;
  const latest = versions.at(-1)!;
  const [data, setData] = useState<{ brief: BriefOut; stress: StressQuestionOut[]; text: string; links: number } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    Promise.all([
      api.brief(project.id),
      api.getStressTest(latest.id),
      api.briefText(project.id),
      api.shareLinks(project.id),
    ]).then(
      ([brief, stress, text, links]) => setData({ brief, stress, text, links: links.length }),
      (e: unknown) => setError(message(e)),
    );
  }, [project.id, latest.id]);

  return (
    <>
      <ErrorNote error={error} />
      {data ? (
        <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
          <section aria-label={w.previewLabel} className="rounded-card border border-line bg-background p-2">
            <p className="flex items-center gap-2 px-3 py-2 text-xs font-medium text-muted">
              <Eye aria-hidden="true" className="size-4" />
              {w.previewLabel}
            </p>
            <div className="rounded-lg border border-line bg-surface p-4 md:p-6">
              <BriefDocument brief={data.brief} stress={data.stress} />
            </div>
          </section>
          <div className="lg:sticky lg:top-20">
            <SharePanel
              text={data.text}
              links={data.links}
              onShare={async () => {
                const path = (await api.share(project.id)).path;
                setData((d) => (d ? { ...d, links: d.links + 1 } : d));
                return `${window.location.origin}${path}`;
              }}
            />
          </div>
        </div>
      ) : null}
    </>
  );
}

// ---- Halaman (client) ---------------------------------------------------------------------
// Server Component tidak bisa mengoper fungsi ke Client Component, jadi tiap halaman dibungkus di sini.

export const ProposalPage = () => <ProjectPage step={1}>{(ctx) => <ProposalView {...ctx} />}</ProjectPage>;
export const FindingsPage = () => <ProjectPage step={2}>{(ctx) => <FindingsView {...ctx} />}</ProjectPage>;
export const StressPage = () => <ProjectPage step={3}>{(ctx) => <StressView {...ctx} />}</ProjectPage>;
// Riwayat & brief berlaku untuk seluruh proyek (versi terbaru vs sebelumnya), tanpa pilihan versi.
export const VersionsPage = () => (
  <ProjectPage step={4} versionPicker={false}>
    {(ctx) => <VersionsView {...ctx} />}
  </ProjectPage>
);
export const BriefPage = () => (
  <ProjectPage step={5} versionPicker={false}>
    {(ctx) => <BriefView {...ctx} />}
  </ProjectPage>
);
