"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";

import { StatusBadge, buttonClass } from "@/components/ui";
import { apiRequest } from "@/lib/api";
import type { Feature, ListResponse, Project } from "@/lib/types";

export default function ProjectPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const project = useQuery({ queryKey: ["project", projectId], queryFn: () => apiRequest<Project>(`/projects/${projectId}`) });
  const features = useQuery({ queryKey: ["features", projectId], queryFn: () => apiRequest<ListResponse<Feature>>(`/projects/${projectId}/features`) });
  if (project.isPending) return <main className="mx-auto max-w-7xl px-6 py-10">Loading project…</main>;
  if (project.isError) return <main className="mx-auto max-w-7xl px-6 py-10 text-red-700">Project could not be loaded.</main>;
  return (
    <main className="mx-auto max-w-7xl px-6 py-10"><div className="flex flex-wrap items-start justify-between gap-6"><div><Link className="text-sm text-blue-700" href="/projects">← Projects</Link><h1 className="mt-3 text-3xl font-bold">{project.data.name}</h1><p className="mt-2 max-w-3xl text-slate-600">{project.data.description ?? "No description"}</p></div><Link className={buttonClass} href={`/projects/${projectId}/features/new`}>Create feature</Link></div>
      <section className="mt-8 grid gap-4 rounded-xl border border-slate-200 bg-white p-6 md:grid-cols-3"><div><p className="text-xs font-semibold uppercase text-slate-500">Owner</p><p className="mt-2">{project.data.owner ?? "Unassigned"}</p></div><div><p className="text-xs font-semibold uppercase text-slate-500">Business context</p><p className="mt-2 text-sm">{project.data.business_context ?? "Not provided"}</p></div><div><p className="text-xs font-semibold uppercase text-slate-500">Technology</p><p className="mt-2 text-sm">{project.data.technology_stack ?? "Not provided"}</p></div></section>
      <div className="mt-10 flex items-center justify-between"><h2 className="text-xl font-semibold">Features</h2><span className="text-sm text-slate-500">{features.data?.total ?? 0} total</span></div><section className="mt-4 grid gap-4">{features.data?.items.map((feature) => <Link key={feature.id} href={`/projects/${projectId}/features/${feature.id}`} className="flex items-center justify-between gap-5 rounded-xl border border-slate-200 bg-white p-5 hover:border-blue-300"><div><h3 className="font-semibold">{feature.name}</h3><p className="mt-1 text-sm text-slate-600">{feature.jira_reference ?? "No JIRA reference"} · {feature.source_count} sources</p></div><StatusBadge status={feature.status} /></Link>)}{features.data?.total === 0 ? <div className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-slate-600">No features have been created.</div> : null}</section>
    </main>
  );
}
