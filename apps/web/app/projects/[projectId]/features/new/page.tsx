"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Field, Input, Textarea, buttonClass, secondaryButtonClass } from "@/components/ui";
import { apiRequest } from "@/lib/api";
import type { Feature, Source, SourceType } from "@/lib/types";

const schema = z.object({ name: z.string().trim().min(1, "Feature name is required"), description: z.string(), jira_reference: z.string(), owner: z.string(), target_release: z.string(), source_type: z.enum(["JIRA_TEXT", "CONFLUENCE_TEXT", "MANUAL_TEXT"]), source_title: z.string(), source_content: z.string() });
type FormValues = z.infer<typeof schema>;

export default function NewFeaturePage() {
  const { projectId } = useParams<{ projectId: string }>(); const router = useRouter(); const queryClient = useQueryClient(); const [step, setStep] = useState(1);
  const form = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { name: "", description: "", jira_reference: "", owner: "", target_release: "", source_type: "JIRA_TEXT", source_title: "", source_content: "" } });
  const create = useMutation({ mutationFn: async (values: FormValues) => { const feature = await apiRequest<Feature>(`/projects/${projectId}/features`, { method: "POST", body: JSON.stringify({ name: values.name, description: values.description, jira_reference: values.jira_reference, owner: values.owner, target_release: values.target_release }) }); if (values.source_content.trim()) await apiRequest<Source>(`/features/${feature.id}/sources`, { method: "POST", body: JSON.stringify({ source_type: values.source_type as SourceType, title: values.source_title || "Initial context", content: values.source_content, original_reference: values.jira_reference || null }) }); return feature; }, onSuccess: async (feature) => { await queryClient.invalidateQueries({ queryKey: ["features", projectId] }); router.push(`/projects/${projectId}/features/${feature.id}`); } });
  return (
    <main className="mx-auto max-w-4xl px-6 py-10"><p className="text-sm font-semibold text-blue-700">Step {step} of 2</p><h1 className="mt-1 text-3xl font-bold">Create feature</h1><div className="mt-5 flex gap-2" aria-label="Feature creation progress"><span className="h-2 flex-1 rounded bg-blue-700" /><span className={`h-2 flex-1 rounded ${step === 2 ? "bg-blue-700" : "bg-slate-200"}`} /></div>
      <form className="mt-8 grid gap-6 rounded-xl border border-slate-200 bg-white p-7" onSubmit={form.handleSubmit((values) => step === 1 ? setStep(2) : create.mutate(values))}>
        {step === 1 ? <><Field label="Feature name" error={form.formState.errors.name?.message}><Input autoFocus {...form.register("name")} /></Field><Field label="Description"><Textarea {...form.register("description")} /></Field><div className="grid gap-5 sm:grid-cols-3"><Field label="JIRA reference"><Input placeholder="PAY-2184" {...form.register("jira_reference")} /></Field><Field label="Owner"><Input {...form.register("owner")} /></Field><Field label="Target release"><Input {...form.register("target_release")} /></Field></div></> : <><Field label="Context type"><select className="rounded-md border border-slate-300 px-3 py-2" {...form.register("source_type")}><option value="JIRA_TEXT">JIRA story and acceptance criteria</option><option value="CONFLUENCE_TEXT">Confluence content</option><option value="MANUAL_TEXT">Additional context</option></select></Field><Field label="Source title"><Input placeholder="PAY-2184 acceptance criteria" {...form.register("source_title")} /></Field><Field label="Source content"><Textarea className="min-h-64" placeholder="Paste the story, acceptance criteria, or other context. This can also be added later." {...form.register("source_content")} /></Field></>}
        {create.isError ? <p role="alert" className="text-sm text-red-700">Feature creation failed. No partial workflow was started.</p> : null}<div className="flex gap-3">{step === 2 ? <button type="button" className={secondaryButtonClass} onClick={() => setStep(1)}>Back</button> : null}<button className={buttonClass} disabled={create.isPending}>{step === 1 ? "Continue to context" : create.isPending ? "Creating…" : "Create feature"}</button></div>
      </form>
    </main>
  );
}
