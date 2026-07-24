"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";

import {
  Field,
  Input,
  StatusBadge,
  Textarea,
  buttonClass,
  secondaryButtonClass,
} from "@/components/ui";
import { apiRequest } from "@/lib/api";
import type {
  Artifact,
  ArtifactDependency,
  ArtifactType,
  ArtifactVersion,
  AuditEvent,
  Feature,
  LLMRun,
  ListResponse,
  Source,
  SourceType,
  Traceability,
  Workflow,
  WorkflowStage,
} from "@/lib/types";

type WorkspaceView = "sources" | "artifacts" | "traceability" | "activity";

const stageArtifactTypes: Record<WorkflowStage, ArtifactType> = {
  FEATURE_BRIEF: "FEATURE_BRIEF",
  SPECIFICATION: "SPECIFICATION",
  PLAN: "IMPLEMENTATION_PLAN",
  TASKS: "TASK_LIST",
};

const stageLabels: Record<WorkflowStage, string> = {
  FEATURE_BRIEF: "Feature Brief",
  SPECIFICATION: "Specification",
  PLAN: "Implementation Plan",
  TASKS: "Tasks",
};

export default function FeatureWorkspacePage() {
  const { projectId, featureId } = useParams<{ projectId: string; featureId: string }>();
  const queryClient = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [view, setView] = useState<WorkspaceView>("sources");
  const [selectedArtifactId, setSelectedArtifactId] = useState<string>();
  const [selectedVersionId, setSelectedVersionId] = useState<string>();
  const [revisionMarkdown, setRevisionMarkdown] = useState("");
  const [type, setType] = useState<Exclude<SourceType, "UPLOADED_FILE">>("JIRA_TEXT");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [reviewComment, setReviewComment] = useState("");

  const feature = useQuery({
    queryKey: ["feature", featureId],
    queryFn: () => apiRequest<Feature>(`/features/${featureId}`),
  });
  const sources = useQuery({
    queryKey: ["sources", featureId],
    queryFn: () => apiRequest<ListResponse<Source>>(`/features/${featureId}/sources`),
  });
  const artifacts = useQuery({
    queryKey: ["artifacts", featureId],
    queryFn: () => apiRequest<ListResponse<Artifact>>(`/features/${featureId}/artifacts`),
  });
  const workflow = useQuery({
    queryKey: ["workflow", featureId],
    queryFn: () => apiRequest<Workflow | null>(`/features/${featureId}/workflow`),
  });
  const audit = useQuery({
    queryKey: ["audit", featureId],
    queryFn: () => apiRequest<ListResponse<AuditEvent>>(`/features/${featureId}/audit-events`),
  });
  const llmRuns = useQuery({
    queryKey: ["llm-runs", workflow.data?.id],
    queryFn: () =>
      apiRequest<ListResponse<LLMRun>>(`/workflows/${workflow.data?.id}/llm-runs`),
    enabled: Boolean(workflow.data),
  });
  const selectedArtifact =
    artifacts.data?.items.find((item) => item.id === selectedArtifactId) ?? artifacts.data?.items[0];
  const versions = useQuery({
    queryKey: ["artifact-versions", selectedArtifact?.id],
    queryFn: () =>
      apiRequest<ListResponse<ArtifactVersion>>(`/artifacts/${selectedArtifact?.id}/versions`),
    enabled: Boolean(selectedArtifact),
  });
  const displayedVersion =
    versions.data?.items.find((item) => item.id === selectedVersionId) ??
    selectedArtifact?.active_version;
  const displayedRun = llmRuns.data?.items.find((run) => run.id === displayedVersion?.llm_run_id);
  const dependencies = useQuery({
    queryKey: ["artifact-dependencies", displayedVersion?.id],
    queryFn: () =>
      apiRequest<ListResponse<ArtifactDependency>>(
        `/artifact-versions/${displayedVersion?.id}/dependencies`,
      ),
    enabled: Boolean(displayedVersion),
  });
  const taskArtifact = artifacts.data?.items.find((item) => item.artifact_type === "TASK_LIST");
  const traceability = useQuery({
    queryKey: ["traceability", taskArtifact?.active_version_id],
    queryFn: () =>
      apiRequest<Traceability>(
        `/artifact-versions/${taskArtifact?.active_version_id}/traceability`,
      ),
    enabled: Boolean(taskArtifact?.active_version_id),
  });

  useEffect(() => {
    setRevisionMarkdown(displayedVersion?.markdown_content ?? "");
  }, [displayedVersion?.id, displayedVersion?.markdown_content]);

  const refreshSources = async () => {
    await queryClient.invalidateQueries({ queryKey: ["sources", featureId] });
    await queryClient.invalidateQueries({ queryKey: ["features", projectId] });
  };
  const refreshArtifacts = async () => {
    await queryClient.invalidateQueries({ queryKey: ["artifacts", featureId] });
    await queryClient.invalidateQueries({ queryKey: ["artifact-versions", selectedArtifact?.id] });
    await queryClient.invalidateQueries({ queryKey: ["artifact-dependencies"] });
  };
  const refreshGovernance = async () => {
    await refreshArtifacts();
    await queryClient.invalidateQueries({ queryKey: ["workflow", featureId] });
    await queryClient.invalidateQueries({ queryKey: ["audit", featureId] });
    await queryClient.invalidateQueries({ queryKey: ["llm-runs", workflow.data?.id] });
  };

  const addManual = useMutation({
    mutationFn: () =>
      apiRequest<Source>(`/features/${featureId}/sources`, {
        method: "POST",
        body: JSON.stringify({
          source_type: type,
          title: title || "Additional context",
          content,
        }),
      }),
    onSuccess: async () => {
      setTitle("");
      setContent("");
      await refreshSources();
    },
  });
  const upload = useMutation({
    mutationFn: async () => {
      const file = fileRef.current?.files?.[0];
      if (!file) throw new Error("Choose a file");
      const body = new FormData();
      body.append("title", title || file.name);
      body.append("file", file);
      return apiRequest<Source>(`/features/${featureId}/sources/uploads`, {
        method: "POST",
        body,
      });
    },
    onSuccess: refreshSources,
  });
  const generateArtifact = useMutation({
    mutationFn: () => {
      if (!workflow.data) throw new Error("Start the workflow before generating");
      return apiRequest<Artifact>(`/workflows/${workflow.data.id}/generate-next`, {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
      });
    },
    onSuccess: async (artifact) => {
      setSelectedArtifactId(artifact.id);
      setView("artifacts");
      await refreshGovernance();
      await queryClient.invalidateQueries({ queryKey: ["traceability"] });
    },
  });
  const createRevision = useMutation({
    mutationFn: () => {
      if (!displayedVersion || displayedVersion.id !== selectedArtifact?.active_version_id) {
        throw new Error("Select the active version before creating a revision");
      }
      return apiRequest<ArtifactVersion>(
        `/artifact-versions/${displayedVersion.id}/revisions`,
        {
          method: "POST",
          headers: { "Idempotency-Key": crypto.randomUUID() },
          body: JSON.stringify({
            structured_content: displayedVersion.structured_content_json,
            markdown_content: revisionMarkdown,
          }),
        },
      );
    },
    onSuccess: async (version) => {
      setSelectedVersionId(version.id);
      await refreshArtifacts();
    },
  });
  const startWorkflow = useMutation({
    mutationFn: () =>
      apiRequest<Workflow>(`/features/${featureId}/workflows`, {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
      }),
    onSuccess: refreshGovernance,
  });
  const reviewAction = useMutation({
    mutationFn: async (action: "submit-review" | "approve" | "request-changes" | "reject") => {
      if (!displayedVersion) throw new Error("Select an artifact version");
      const body =
        action === "approve"
          ? { content_hash: displayedVersion.content_hash, comment: reviewComment || undefined }
          : action === "request-changes"
            ? { comment: reviewComment }
            : action === "reject"
              ? { comment: reviewComment || undefined }
              : undefined;
      return apiRequest<unknown>(`/artifact-versions/${displayedVersion.id}/${action}`, {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
        body: body ? JSON.stringify(body) : undefined,
      });
    },
    onSuccess: async () => {
      setReviewComment("");
      await refreshGovernance();
    },
  });
  const restartStage = useMutation({
    mutationFn: () => {
      const step = workflow.data?.steps.find((item) => item.stage === workflow.data?.current_stage);
      if (!workflow.data || !step) throw new Error("No current workflow step");
      return apiRequest(`/workflows/${workflow.data.id}/steps/${step.id}/restart`, {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
      });
    },
    onSuccess: refreshGovernance,
  });

  if (feature.isPending) return <main className="mx-auto max-w-7xl px-6 py-10">Loading feature…</main>;
  if (feature.isError) {
    return <main className="mx-auto max-w-7xl px-6 py-10 text-red-700">Feature could not be loaded.</main>;
  }

  return (
    <main className="mx-auto max-w-[1500px] px-6 py-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link className="text-sm text-blue-700" href={`/projects/${projectId}`}>← Project</Link>
          <h1 className="mt-2 text-2xl font-bold">{feature.data.name}</h1>
          <p className="mt-1 text-sm text-slate-600">
            {feature.data.jira_reference ?? "No JIRA reference"} · {feature.data.owner ?? "Unassigned"}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {workflow.data?.status === "COMPLETED" ? (
            <StatusBadge status="READY FOR DEVELOPMENT" />
          ) : workflow.data ? (
            <StatusBadge status={workflow.data.status} />
          ) : null}
          {!workflow.isPending && !workflow.data ? (
            <button className={buttonClass} onClick={() => startWorkflow.mutate()}>
              Start governed workflow
            </button>
          ) : null}
        </div>
      </div>

      <div className="mt-7 grid min-h-[650px] gap-5 lg:grid-cols-[240px_minmax(0,1fr)_360px]">
        <aside className="min-w-0 rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Feature explorer</p>
          <nav className="mt-4 grid gap-2 text-sm">
            <button
              className={`rounded px-3 py-2 text-left ${view === "sources" ? "bg-blue-50 font-semibold text-blue-800" : "hover:bg-slate-50"}`}
              onClick={() => setView("sources")}
            >
              Sources <span className="float-right">{sources.data?.total ?? 0}</span>
            </button>
            <button
              className={`rounded px-3 py-2 text-left ${view === "activity" ? "bg-blue-50 font-semibold text-blue-800" : "hover:bg-slate-50"}`}
              onClick={() => setView("activity")}
            >
              Activity <span className="float-right">{audit.data?.total ?? 0}</span>
            </button>
            {taskArtifact ? (
              <button
                className={`rounded px-3 py-2 text-left ${view === "traceability" ? "bg-blue-50 font-semibold text-blue-800" : "hover:bg-slate-50"}`}
                onClick={() => setView("traceability")}
              >
                Traceability
              </button>
            ) : null}
            {artifacts.data?.items.map((artifact) => (
              <button
                key={artifact.id}
                className={`rounded px-3 py-2 text-left ${view === "artifacts" && selectedArtifact?.id === artifact.id ? "bg-blue-50 font-semibold text-blue-800" : "hover:bg-slate-50"}`}
                onClick={() => {
                  setView("artifacts");
                  setSelectedArtifactId(artifact.id);
                  setSelectedVersionId(undefined);
                }}
              >
                {artifact.title}
                <span className="float-right">v{artifact.active_version?.version_number}</span>
              </button>
            ))}
            {workflow.data?.status === "ACTIVE" &&
            workflow.data.steps.find((step) => step.stage === workflow.data?.current_stage)
              ?.status === "AVAILABLE" &&
            !artifacts.data?.items.some(
              (artifact) =>
                artifact.artifact_type === stageArtifactTypes[workflow.data!.current_stage],
            ) ? (
              <button
                className="px-3 py-2 text-left text-blue-700 disabled:text-slate-400"
                disabled={generateArtifact.isPending}
                onClick={() => generateArtifact.mutate()}
              >
                {generateArtifact.isPending
                  ? `● Generating ${stageLabels[workflow.data.current_stage]}…`
                  : `+ Generate ${stageLabels[workflow.data.current_stage]}`}
              </button>
            ) : null}
            {generateArtifact.isError ? (
              <span role="alert" className="px-3 text-xs text-red-700">
                {generateArtifact.error.message}
              </span>
            ) : null}
            {workflow.data?.steps.map((step) => (
              <span key={step.id} className="px-3 py-2 text-slate-500">
                {step.status === "COMPLETED" ? "✓" : step.status === "LOCKED" ? "○" : "●"}{" "}
                {step.stage.replaceAll("_", " ")} · {step.status.replaceAll("_", " ")}
              </span>
            ))}
          </nav>
        </aside>

        <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-6">
          {view === "sources" ? (
            <SourceReview sources={sources.data?.items ?? []} loading={sources.isPending} />
          ) : view === "activity" ? (
            <ActivityHistory events={audit.data?.items ?? []} />
          ) : view === "traceability" ? (
            <TraceabilityMatrix
              traceability={traceability.data}
              loading={traceability.isPending}
            />
          ) : selectedArtifact && displayedVersion ? (
            <ArtifactReview
              artifact={selectedArtifact}
              version={displayedVersion}
              versions={versions.data?.items ?? []}
              run={displayedRun}
              dependencies={dependencies.data?.items ?? []}
              onSelectVersion={setSelectedVersionId}
            />
          ) : (
            <div className="grid min-h-96 place-items-center text-slate-500">Create an artifact draft to begin.</div>
          )}
        </section>

        <aside className="min-w-0 rounded-xl border border-slate-200 bg-white p-5">
          {view === "sources" ? (
            <SourceEditor
              type={type}
              title={title}
              content={content}
              fileRef={fileRef}
              pending={addManual.isPending || upload.isPending}
              failed={addManual.isError || upload.isError}
              onType={setType}
              onTitle={setTitle}
              onContent={setContent}
              onAdd={() => addManual.mutate()}
              onUpload={() => upload.mutate()}
            />
          ) : view === "activity" ? (
            <div><h2 className="font-semibold">Governance history</h2><p className="mt-2 text-sm text-slate-600">Append-only workflow and review events.</p></div>
          ) : view === "traceability" ? (
            <div><h2 className="font-semibold">Traceability</h2><p className="mt-2 text-sm text-slate-600">This matrix is derived from immutable structured artifact versions and cannot be edited directly.</p></div>
          ) : displayedVersion ? (
            <RevisionEditor
              version={displayedVersion}
              activeVersionId={selectedArtifact?.active_version_id}
              value={revisionMarkdown}
              pending={createRevision.isPending}
              failed={createRevision.isError}
              onChange={setRevisionMarkdown}
              onCreate={() => createRevision.mutate()}
            />
          ) : null}
        </aside>
      </div>
      {view === "artifacts" && displayedVersion ? (
        <ReviewBar
          version={displayedVersion}
          workflow={workflow.data}
          comment={reviewComment}
          pending={reviewAction.isPending || restartStage.isPending}
          error={
            generateArtifact.error instanceof Error
              ? generateArtifact.error.message
              : reviewAction.error instanceof Error
                ? reviewAction.error.message
                : null
          }
          onComment={setReviewComment}
          onAction={(action) => reviewAction.mutate(action)}
          onRestart={() => restartStage.mutate()}
          onGenerate={() => generateArtifact.mutate()}
          generating={generateArtifact.isPending}
        />
      ) : null}
    </main>
  );
}

function SourceReview({ sources, loading }: { sources: Source[]; loading: boolean }) {
  return (
    <>
      <h2 className="text-lg font-semibold">Source review</h2>
      <p className="mt-1 text-sm text-slate-600">Only sources marked Ready will be available to generation.</p>
      <div className="mt-6 grid gap-4">
        {loading ? <p>Loading sources…</p> : null}
        {sources.map((source) => (
          <article key={source.id} className="rounded-lg border border-slate-200 p-4">
            <div className="flex items-start justify-between gap-4">
              <div><h3 className="font-semibold">{source.title}</h3><p className="mt-1 text-xs text-slate-500">{source.source_type.replaceAll("_", " ")} · {new Date(source.created_at).toLocaleString()}</p></div>
              <StatusBadge status={source.processing_status} />
            </div>
            {source.error_message ? <p className="mt-3 rounded bg-red-50 p-3 text-sm text-red-700">{source.error_message}</p> : null}
            <pre className="mt-3 max-h-40 overflow-auto whitespace-pre-wrap text-sm text-slate-700">{source.extracted_content?.slice(0, 1000) ?? "No extracted content"}</pre>
          </article>
        ))}
        {sources.length === 0 ? <div className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-slate-500">Add JIRA, Confluence, manual, or file context.</div> : null}
      </div>
    </>
  );
}

function ArtifactReview({ artifact, version, versions, run, dependencies, onSelectVersion }: { artifact: Artifact; version: ArtifactVersion; versions: ArtifactVersion[]; run?: LLMRun; dependencies: ArtifactDependency[]; onSelectVersion: (id: string) => void }) {
  return (
    <>
      <div className="flex flex-wrap items-start justify-between gap-4"><div><h2 className="text-lg font-semibold">{artifact.title} — Version {version.version_number}</h2><p className="mt-1 font-mono text-xs text-slate-500">{version.content_hash}</p></div><StatusBadge status={version.status} /></div>
      {run ? (
        <dl className="mt-4 grid gap-3 rounded-lg bg-slate-50 p-4 text-xs sm:grid-cols-4">
          <div><dt className="text-slate-500">Provider / model</dt><dd className="mt-1 font-medium">{run.provider} · {run.model}</dd></div>
          <div><dt className="text-slate-500">Prompt</dt><dd className="mt-1 font-medium">{run.prompt_version}</dd></div>
          <div><dt className="text-slate-500">Tokens</dt><dd className="mt-1 font-medium">{run.input_tokens ?? "—"} in · {run.output_tokens ?? "—"} out</dd></div>
          <div><dt className="text-slate-500">Latency</dt><dd className="mt-1 font-medium">{run.latency_ms ?? "—"} ms</dd></div>
        </dl>
      ) : null}
      <div className="mt-4 rounded-lg border border-slate-200 p-4 text-xs">
        <p className="font-semibold text-slate-700">Exact input dependencies</p>
        {dependencies.length ? (
          <ul className="mt-2 grid gap-1 font-mono text-slate-500">
            {dependencies.map((dependency) => (
              <li key={dependency.id}>{dependency.depends_on_artifact_version_id}</li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 text-slate-500">Source context (no upstream artifact)</p>
        )}
      </div>
      <div className="mt-5 flex flex-wrap gap-2" aria-label="Version history">{versions.map((item) => <button key={item.id} className={item.id === version.id ? buttonClass : secondaryButtonClass} onClick={() => onSelectVersion(item.id)}>v{item.version_number}</button>)}</div>
      <article className="prose prose-slate mt-8 max-w-none"><ReactMarkdown>{version.markdown_content}</ReactMarkdown></article>
    </>
  );
}

function TraceabilityMatrix({
  traceability,
  loading,
}: {
  traceability?: Traceability;
  loading: boolean;
}) {
  if (loading) return <p>Loading traceability…</p>;
  if (!traceability) {
    return <p className="text-slate-500">Generate Tasks to build the traceability matrix.</p>;
  }
  return (
    <>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold">Acceptance criteria traceability</h2>
          <p className="mt-1 text-sm text-slate-600">
            Exact governed chain from Feature Brief through actionable Tasks.
          </p>
        </div>
        <StatusBadge status={traceability.complete ? "COMPLETE" : "INCOMPLETE"} />
      </div>
      <div className="mt-6 overflow-x-auto">
        <table className="min-w-full border-collapse text-left text-sm">
          <caption className="sr-only">Acceptance criteria mapped to requirements, plan steps, and tasks</caption>
          <thead>
            <tr className="border-b border-slate-200 text-slate-500">
              <th className="p-3">Acceptance criterion</th>
              <th className="p-3">Requirements</th>
              <th className="p-3">Plan steps</th>
              <th className="p-3">Tasks</th>
            </tr>
          </thead>
          <tbody>
            {traceability.rows.map((row) => (
              <tr key={row.acceptance_criterion_id} className="border-b border-slate-100 align-top">
                <td className="p-3">
                  <strong>{row.acceptance_criterion_id}</strong>
                  <p className="mt-1 text-slate-600">{row.acceptance_criterion}</p>
                </td>
                <td className="p-3 font-mono text-xs">{row.requirement_ids.join(", ")}</td>
                <td className="p-3 font-mono text-xs">{row.plan_step_ids.join(", ")}</td>
                <td className="p-3 font-mono text-xs">{row.task_ids.join(", ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <dl className="mt-6 grid gap-2 break-all rounded-lg bg-slate-50 p-4 font-mono text-xs text-slate-500">
        <div><dt className="inline font-sans font-semibold">Brief: </dt><dd className="inline">{traceability.brief_version_id}</dd></div>
        <div><dt className="inline font-sans font-semibold">Specification: </dt><dd className="inline">{traceability.specification_version_id}</dd></div>
        <div><dt className="inline font-sans font-semibold">Plan: </dt><dd className="inline">{traceability.plan_version_id}</dd></div>
        <div><dt className="inline font-sans font-semibold">Tasks: </dt><dd className="inline">{traceability.task_version_id}</dd></div>
      </dl>
    </>
  );
}

function ActivityHistory({ events }: { events: AuditEvent[] }) {
  return (
    <>
      <h2 className="text-lg font-semibold">Activity history</h2>
      <p className="mt-1 text-sm text-slate-600">Authoritative workflow events, newest first.</p>
      <div className="mt-6 grid gap-3">
        {events.map((event) => (
          <article key={event.id} className="rounded-lg border border-slate-200 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <strong className="text-sm">{event.event_type.replaceAll("_", " ")}</strong>
              <time className="text-xs text-slate-500">{new Date(event.created_at).toLocaleString()}</time>
            </div>
            <p className="mt-2 font-mono text-xs text-slate-500">{event.aggregate_type} · {event.aggregate_id}</p>
          </article>
        ))}
        {events.length === 0 ? <p className="rounded-lg border border-dashed p-8 text-center text-slate-500">No governed actions yet.</p> : null}
      </div>
    </>
  );
}

type ReviewActionName = "submit-review" | "approve" | "request-changes" | "reject";

function ReviewBar({ version, workflow, comment, pending, error, onComment, onAction, onRestart, onGenerate, generating }: {
  version: ArtifactVersion;
  workflow: Workflow | null | undefined;
  comment: string;
  pending: boolean;
  error: string | null;
  onComment: (value: string) => void;
  onAction: (action: ReviewActionName) => void;
  onRestart: () => void;
  onGenerate: () => void;
  generating: boolean;
}) {
  const current = workflow?.steps.find((step) => step.stage === workflow.current_stage);
  return (
    <section className="sticky bottom-4 mt-5 rounded-xl border border-slate-300 bg-white/95 p-4 shadow-lg backdrop-blur" aria-label="Artifact review actions">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-semibold">Review version {version.version_number}</p>
          <p className="mt-1 font-mono text-xs text-slate-500">Approval binds to {version.content_hash}</p>
        </div>
        {!workflow ? <p className="text-sm text-amber-700">Start the governed workflow before submitting.</p> : null}
        {workflow && version.status === "DRAFT" ? (
          <button className={buttonClass} disabled={pending || current?.status === "LOCKED"} onClick={() => onAction("submit-review")}>Submit for review</button>
        ) : null}
        {version.status === "REVIEW_PENDING" ? (
          <div className="flex flex-1 flex-wrap items-end justify-end gap-2">
            <Field label="Review comment">
              <Input className="min-w-64" value={comment} onChange={(event) => onComment(event.target.value)} placeholder="Required when requesting changes" />
            </Field>
            <button className={secondaryButtonClass} disabled={pending} onClick={() => onAction("reject")}>Reject</button>
            <button className={secondaryButtonClass} disabled={pending || !comment.trim()} onClick={() => onAction("request-changes")}>Request changes</button>
            <button className={buttonClass} disabled={pending} onClick={() => onAction("approve")}>Approve and continue</button>
          </div>
        ) : null}
        {version.status === "CHANGES_REQUESTED" ? <div className="flex items-center gap-3"><p className="text-sm text-amber-700">The reviewed version is preserved.</p><button className={buttonClass} disabled={pending || generating} onClick={onGenerate}>{generating ? "Regenerating…" : "Regenerate with feedback"}</button></div> : null}
        {version.status === "REJECTED" && workflow?.status === "PAUSED" ? <button className={buttonClass} disabled={pending} onClick={onRestart}>Restart stage</button> : null}
        {version.status === "REJECTED" && workflow?.status === "ACTIVE" ? <button className={buttonClass} disabled={pending || generating} onClick={onGenerate}>{generating ? "Generating…" : "Generate a new approach"}</button> : null}
        {version.status === "APPROVED" ? <p className="text-sm font-medium text-emerald-700">{workflow?.status === "COMPLETED" ? "Approved. Workflow is Ready for Development." : "Approved. The next stage is unlocked."}</p> : null}
      </div>
      {error ? <p role="alert" className="mt-3 text-sm text-red-700">{error}</p> : null}
    </section>
  );
}

type SourceEditorProps = {
  type: Exclude<SourceType, "UPLOADED_FILE">; title: string; content: string;
  fileRef: React.RefObject<HTMLInputElement | null>; pending: boolean; failed: boolean;
  onType: (value: Exclude<SourceType, "UPLOADED_FILE">) => void; onTitle: (value: string) => void;
  onContent: (value: string) => void; onAdd: () => void; onUpload: () => void;
};

function SourceEditor(props: SourceEditorProps) {
  return <><h2 className="font-semibold">Add context</h2><div className="mt-5 grid gap-4"><Field label="Type"><select className="rounded-md border border-slate-300 px-3 py-2" value={props.type} onChange={(event) => props.onType(event.target.value as SourceEditorProps["type"])}><option value="JIRA_TEXT">JIRA text</option><option value="CONFLUENCE_TEXT">Confluence text</option><option value="MANUAL_TEXT">Manual text</option></select></Field><Field label="Title"><Input value={props.title} onChange={(event) => props.onTitle(event.target.value)} /></Field><Field label="Content"><Textarea value={props.content} onChange={(event) => props.onContent(event.target.value)} /></Field><button className={buttonClass} disabled={!props.content.trim() || props.pending} onClick={props.onAdd}>Add text source</button><div className="border-t border-slate-200 pt-4"><Field label="Upload .txt, .md, or text PDF"><Input ref={props.fileRef} type="file" accept=".txt,.md,.pdf" /></Field><button className={`${secondaryButtonClass} mt-3 w-full`} disabled={props.pending} onClick={props.onUpload}>Upload file</button></div>{props.failed ? <p role="alert" className="text-sm text-red-700">Source could not be added.</p> : null}</div></>;
}

function RevisionEditor({ version, activeVersionId, value, pending, failed, onChange, onCreate }: { version: ArtifactVersion; activeVersionId?: string | null; value: string; pending: boolean; failed: boolean; onChange: (value: string) => void; onCreate: () => void }) {
  const active = version.id === activeVersionId;
  return <><h2 className="font-semibold">Create revision</h2><p className="mt-2 text-sm text-slate-600">Content is never edited in place. Saving creates the next immutable version.</p><Field label="Markdown"><Textarea className="mt-5 min-h-[420px] font-mono text-xs" value={value} disabled={!active} onChange={(event) => onChange(event.target.value)} /></Field><button className={`${buttonClass} mt-4 w-full`} disabled={!active || pending || value === version.markdown_content} onClick={onCreate}>{pending ? "Creating…" : "Create new revision"}</button>{!active ? <p className="mt-3 text-sm text-amber-700">Historical versions are read-only. Select the active version to revise.</p> : null}{failed ? <p role="alert" className="mt-3 text-sm text-red-700">Revision could not be created.</p> : null}</>;
}
