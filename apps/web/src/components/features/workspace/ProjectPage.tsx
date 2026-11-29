"use client";

import { ArrowRight, CircleAlert, LoaderCircle } from "lucide-react";
import Link from "next/link";
import { useEffect, type ReactNode } from "react";
import { buttonClass } from "@/components/ui/Button";
import type { ProjectOut, VersionOut } from "@/lib/api";
import { copy } from "@/lib/copy";
import { useProject } from "./useProject";

export interface ProjectContext {
  project: ProjectOut;
  versions: VersionOut[];
  version: VersionOut;
  unit: "page" | "section";
  reload: () => void;
}

interface ProjectPageProps {
  step: number; // 1-based, urutan di copy.steps
  versionPicker?: boolean;
  children: (ctx: ProjectContext) => ReactNode;
}

/** Kerangka seragam tiap halaman alur kerja: langkah, judul, penjelasan, pilihan versi, isi,
 *  dan tautan ke langkah berikutnya. Satu konsep per halaman. */
export function ProjectPage({ step, versionPicker = true, children }: ProjectPageProps) {
  const { state, version, setVersionId, unit, reload } = useProject();
  const steps = copy.steps;
  const current = steps[step - 1];
  const next = steps[step];

  return (
    <main className="flex flex-1 flex-col bg-surface">
      <header className="border-b border-line px-4 pt-6 md:px-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-xs font-semibold text-brand-strong">{copy.stepLabel(step, steps.length)}</p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight">{current.title}</h1>
            <p className="mt-1 max-w-3xl text-sm text-muted">{current.description}</p>
          </div>
          {next ? (
            <Link
              href={next.href}
              aria-label={`${copy.nextStep}: ${next.short}`}
              className={buttonClass("primary", "shrink-0")}
            >
              {next.short}
              <ArrowRight aria-hidden="true" className="size-4" />
            </Link>
          ) : null}
        </div>

        <ol className="-mb-px mt-5 flex gap-6 overflow-x-auto [scrollbar-width:none]" aria-label={copy.shell.workflow}>
          {steps.map((s, i) => (
            <li key={s.href}>
              <Link
                href={s.href}
                aria-current={i + 1 === step ? "step" : undefined}
                className={`inline-flex min-h-11 items-center gap-1.5 whitespace-nowrap border-b-2 text-sm ${
                  i + 1 === step
                    ? "border-brand font-semibold text-foreground"
                    : "border-transparent text-muted hover:border-line hover:text-foreground"
                }`}
              >
                <span className="tabular-nums">{i + 1}.</span>
                {s.short}
              </Link>
            </li>
          ))}
        </ol>
      </header>

      <div className="flex-1 px-4 py-6 md:px-8">
        {state.status === "loading" ? <p className="text-sm text-muted">{copy.workspace.loading}</p> : null}
        {state.status === "error" ? (
          <p role="alert" className="flex items-start gap-2 rounded-lg bg-tone-danger-bg p-3 text-sm text-tone-danger-fg">
            <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
            {state.message}
          </p>
        ) : null}
        {state.status === "none" ? (
          <div className="mx-auto max-w-md rounded-card border border-dashed border-line p-8 text-center">
            <p className="text-sm text-muted">{copy.workspace.empty}</p>
            <Link href="/upload" className={buttonClass("primary", "mt-4")}>
              {copy.workspace.goUpload}
            </Link>
          </div>
        ) : null}

        {state.status === "ready" && version ? (
          <div className="space-y-6">
            {versionPicker && state.versions.length > 0 ? (
              <div className="flex flex-wrap items-center gap-2" role="group" aria-label={copy.workspace.version}>
                <span className="text-xs font-medium text-muted">{copy.workspace.version}</span>
                {state.versions.map((v) => (
                  <button
                    key={v.id}
                    type="button"
                    aria-pressed={v.id === version.id}
                    onClick={() => setVersionId(v.id)}
                    title={v.filename}
                    className={`min-h-9 max-w-xs truncate rounded-full border px-3 text-sm ${
                      v.id === version.id ? "border-brand bg-brand-soft font-medium text-brand-strong" : "border-line"
                    }`}
                  >
                    v{v.version_no}
                  </button>
                ))}
                <span className="truncate text-xs text-muted">{version.filename}</span>
              </div>
            ) : null}

            <AiStatus status={version.ai_status} reload={reload} />
            {/* Kunci ikut status AI: saat AI selesai, isi halaman dimuat ulang dengan elemen baru. */}
            <div key={`${version.id}:${version.ai_status ?? ""}`} className="space-y-6">
              {children({ project: state.project, versions: state.versions, version, unit, reload })}
            </div>

          </div>
        ) : null}
      </div>
    </main>
  );
}

const POLL_MS = 5000;

/** Status pembacaan LLM di latar belakang; memeriksa ulang berkala selama masih berjalan. */
function AiStatus({ status, reload }: { status: VersionOut["ai_status"]; reload: () => void }) {
  useEffect(() => {
    if (status !== "running") return;
    const id = window.setInterval(reload, POLL_MS);
    return () => window.clearInterval(id);
  }, [status, reload]);

  if (status === "running") {
    return (
      <p role="status" className="flex items-center gap-2 rounded-lg bg-surface-muted p-3 text-sm">
        <LoaderCircle aria-hidden="true" className="size-4 shrink-0 animate-spin text-brand-strong" />
        {copy.workspace.aiRunning}
      </p>
    );
  }
  if (status === "failed") {
    return (
      <p role="status" className="flex items-start gap-2 rounded-lg bg-tone-warning-bg p-3 text-sm text-tone-warning-fg">
        <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
        {copy.workspace.aiFailed}
      </p>
    );
  }
  return null;
}
