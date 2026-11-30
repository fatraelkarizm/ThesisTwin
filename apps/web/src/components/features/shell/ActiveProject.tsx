"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type ProjectOut } from "@/lib/api";
import { copy, programLabel } from "@/lib/copy";
import { PROJECT_EVENT, savedProjectId } from "@/lib/project";

/** Chip proyek aktif di topbar: judul & prodi dari proyek yang tersimpan di browser. Ikut berganti
 *  saat proyek dibuat/diganti/dihapus (PROJECT_EVENT). */
export function ActiveProject() {
  const [project, setProject] = useState<ProjectOut | null>(null);

  useEffect(() => {
    let alive = true;
    const load = () => {
      const pid = savedProjectId();
      if (!pid) return setProject(null);
      // Jawaban yang tiba setelah proyek diganti/dikosongkan ("Proyek Baru") diabaikan.
      const current = () => alive && savedProjectId() === pid;
      api.project(pid).then(
        (p) => current() && setProject(p),
        () => current() && setProject(null),
      );
    };
    load();
    window.addEventListener(PROJECT_EVENT, load);
    return () => {
      alive = false;
      window.removeEventListener(PROJECT_EVENT, load);
    };
  }, []);

  const s = copy.shell;
  const title = project?.title ?? s.noProject;
  return (
    <Link
      href={project ? "/proyek" : "/upload"}
      className="ml-1 hidden max-w-64 items-center gap-2 rounded-full border border-line py-1 pl-1 pr-3 hover:bg-surface-muted lg:flex"
    >
      <span
        aria-hidden="true"
        className="flex size-8 shrink-0 items-center justify-center rounded-full bg-brand-soft text-xs font-semibold text-brand-strong"
      >
        {title.match(/\p{L}/u)?.[0]?.toUpperCase() ?? "?"}
      </span>
      <span className="min-w-0 leading-tight">
        <span className="block truncate text-sm font-medium">{title}</span>
        <span className="block truncate text-xs text-muted">
          {project ? programLabel(project.program) : s.noProjectHint}
        </span>
      </span>
    </Link>
  );
}
