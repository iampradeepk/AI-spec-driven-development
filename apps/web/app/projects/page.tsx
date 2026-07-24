"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { buttonClass } from "@/components/ui";
import { apiRequest } from "@/lib/api";
import type { ListResponse, Project } from "@/lib/types";

export default function ProjectsPage() {
  const projects = useQuery({ queryKey: ["projects"], queryFn: () => apiRequest<ListResponse<Project>>("/projects") });
  return (
    <main className="mx-auto max-w-7xl px-6 py-10">
      <div className="flex items-start justify-between gap-6"><div><p className="text-sm font-semibold text-blue-700">Workspace</p><h1 className="mt-1 text-3xl font-bold">My projects</h1><p className="mt-2 text-slate-600">Organize feature context before governed generation begins.</p></div><Link className={buttonClass} href="/projects/new">Create project</Link></div>
      {projects.isPending ? <p className="mt-10 text-slate-600">Loading projects…</p> : null}
      {projects.isError ? <div role="alert" className="mt-10 rounded-lg border border-red-200 bg-red-50 p-4 text-red-800">The API is unavailable. Start FastAPI and PostgreSQL, then retry.</div> : null}
      {projects.data?.total === 0 ? <div className="mt-10 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center"><h2 className="text-lg font-semibold">No projects yet</h2><p className="mt-2 text-slate-600">Create the first governed workspace.</p></div> : null}
      <section className="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-3">{projects.data?.items.map((project) => <Link key={project.id} href={`/projects/${project.id}`} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-blue-300 hover:shadow-md"><div className="flex items-start justify-between gap-4"><h2 className="text-lg font-semibold">{project.name}</h2><span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold">{project.feature_count} features</span></div><p className="mt-3 line-clamp-2 min-h-12 text-sm text-slate-600">{project.description ?? "No description"}</p><p className="mt-5 text-xs text-slate-500">Owner: {project.owner ?? "Unassigned"}</p></Link>)}</section>
    </main>
  );
}
