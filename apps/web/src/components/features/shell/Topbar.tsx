import { BookOpenCheck, Plus, Upload } from "lucide-react";
import Link from "next/link";
import { buttonClass } from "@/components/ui/Button";
import { copy } from "@/lib/copy";
import { ActiveProject } from "./ActiveProject";
import { MobileNav } from "./MobileNav";

export function Topbar() {
  const s = copy.shell;
  return (
    <header className="sticky top-0 z-10 flex h-16 items-center gap-3 border-b border-line bg-surface/90 px-4 backdrop-blur md:px-6">
      <MobileNav />
      <span className="flex size-8 items-center justify-center rounded-lg bg-brand text-brand-fg md:hidden">
        <BookOpenCheck aria-hidden="true" className="size-4" />
        <span className="sr-only">{s.appName}</span>
      </span>

      <div className="ml-auto flex items-center gap-2">
        <Link href="/upload" aria-label={s.upload} className={buttonClass("secondary")}>
          <Upload aria-hidden="true" className="size-4" />
          <span className="hidden sm:inline">{s.upload}</span>
        </Link>
        <Link href="/upload?baru=1" aria-label={s.newProject} className={buttonClass("primary")}>
          <Plus aria-hidden="true" className="size-4" />
          <span className="hidden sm:inline">{s.newProject}</span>
        </Link>
        <ActiveProject />
      </div>
    </header>
  );
}
