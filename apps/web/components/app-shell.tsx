import Link from "next/link";

export function AppShell({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <>
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <Link className="font-semibold tracking-tight" href="/projects">Governed Spec Workspace</Link>
          <div className="flex items-center gap-4 text-sm text-slate-600">
            <span className="rounded-full bg-emerald-50 px-3 py-1 text-emerald-700">Development mode</span>
            <Link href="/login">Developer</Link>
          </div>
        </div>
      </header>
      {children}
    </>
  );
}
