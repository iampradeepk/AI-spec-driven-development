"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Field, Input, Textarea, buttonClass } from "@/components/ui";
import { apiRequest } from "@/lib/api";
import type { Project } from "@/lib/types";

const schema = z.object({ name: z.string().trim().min(1, "Project name is required").max(200), description: z.string(), owner: z.string(), business_context: z.string(), technology_stack: z.string() });
type FormValues = z.infer<typeof schema>;

export default function NewProjectPage() {
  const router = useRouter(); const queryClient = useQueryClient();
  const form = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { name: "", description: "", owner: "", business_context: "", technology_stack: "" } });
  const create = useMutation({ mutationFn: (values: FormValues) => apiRequest<Project>("/projects", { method: "POST", body: JSON.stringify(values) }), onSuccess: async (project) => { await queryClient.invalidateQueries({ queryKey: ["projects"] }); router.push(`/projects/${project.id}`); } });
  return (
    <main className="mx-auto max-w-3xl px-6 py-10"><p className="text-sm font-semibold text-blue-700">New workspace</p><h1 className="mt-1 text-3xl font-bold">Create project</h1>
      <form className="mt-8 grid gap-6 rounded-xl border border-slate-200 bg-white p-7 shadow-sm" onSubmit={form.handleSubmit((values) => create.mutate(values))}>
        <Field label="Project name" error={form.formState.errors.name?.message}><Input autoFocus {...form.register("name")} /></Field><Field label="Description"><Textarea {...form.register("description")} /></Field><Field label="Owner"><Input placeholder="Team or person" {...form.register("owner")} /></Field><Field label="Business context"><Textarea {...form.register("business_context")} /></Field><Field label="Technology stack"><Textarea placeholder="Next.js, FastAPI, PostgreSQL…" {...form.register("technology_stack")} /></Field>
        {create.isError ? <p role="alert" className="text-sm text-red-700">Project creation failed. Check the API and try again.</p> : null}<div><button className={buttonClass} disabled={create.isPending}>{create.isPending ? "Creating…" : "Create project"}</button></div>
      </form>
    </main>
  );
}
