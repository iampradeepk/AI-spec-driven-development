export type Project = {
  id: string;
  name: string;
  description: string | null;
  owner: string | null;
  business_context: string | null;
  technology_stack: string | null;
  created_at: string;
  updated_at: string;
  feature_count: number;
};

export type Feature = {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  jira_reference: string | null;
  owner: string | null;
  target_release: string | null;
  status: "DRAFT";
  created_at: string;
  updated_at: string;
  source_count: number;
};

export type SourceType = "MANUAL_TEXT" | "JIRA_TEXT" | "CONFLUENCE_TEXT" | "UPLOADED_FILE";
export type ProcessingStatus = "PENDING" | "PROCESSING" | "READY" | "FAILED";

export type Source = {
  id: string;
  project_id: string;
  feature_id: string;
  source_type: SourceType;
  title: string;
  original_reference: string | null;
  extracted_content: string | null;
  processing_status: ProcessingStatus;
  error_message: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type ListResponse<T> = { items: T[]; total: number };

export type ArtifactType =
  | "PROJECT_ADD"
  | "PROJECT_SDD"
  | "FEATURE_BRIEF"
  | "FEATURE_ARCHITECTURE"
  | "SEQUENCE_DIAGRAM"
  | "FLOW_DIAGRAM"
  | "SPECIFICATION"
  | "IMPLEMENTATION_PLAN"
  | "TASK_LIST"
  | "TEST_PLAN"
  | "SECURITY_REVIEW";

export type ArtifactVersionStatus =
  | "DRAFT"
  | "REVIEW_PENDING"
  | "CHANGES_REQUESTED"
  | "APPROVED"
  | "REJECTED"
  | "SUPERSEDED";

export type ArtifactVersion = {
  id: string;
  artifact_id: string;
  version_number: number;
  status: ArtifactVersionStatus;
  markdown_content: string;
  structured_content_json: Record<string, unknown>;
  content_hash: string;
  schema_version: string;
  renderer_version: string;
  created_by_type: "HUMAN" | "LLM" | "SYSTEM";
  created_by_id: string | null;
  llm_run_id: string | null;
  created_at: string;
};

export type Artifact = {
  id: string;
  project_id: string;
  feature_id: string;
  artifact_type: ArtifactType;
  title: string;
  active_version_id: string | null;
  active_version: ArtifactVersion | null;
  created_at: string;
  updated_at: string;
};

export type WorkflowStage = "FEATURE_BRIEF" | "SPECIFICATION" | "PLAN" | "TASKS";
export type WorkflowStepStatus =
  | "LOCKED"
  | "AVAILABLE"
  | "REVIEW_PENDING"
  | "CHANGES_REQUESTED"
  | "REJECTED"
  | "COMPLETED";

export type WorkflowStep = {
  id: string;
  workflow_run_id: string;
  stage: WorkflowStage;
  sequence_number: number;
  status: WorkflowStepStatus;
  input_artifact_version_ids: string[];
  output_artifact_version_id: string | null;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
};

export type Workflow = {
  id: string;
  feature_id: string;
  workflow_template_id: string;
  current_stage: WorkflowStage;
  status: "ACTIVE" | "PAUSED" | "COMPLETED" | "CANCELLED";
  started_at: string;
  completed_at: string | null;
  updated_at: string;
  steps: WorkflowStep[];
};

export type AuditEvent = {
  id: string;
  feature_id: string;
  actor_id: string | null;
  event_type: string;
  aggregate_type: string;
  aggregate_id: string;
  data_json: Record<string, unknown>;
  created_at: string;
};

export type LLMRun = {
  id: string;
  workflow_step_id: string;
  provider: string;
  model: string;
  capability: string;
  prompt_version: string;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_cost: string | null;
  latency_ms: number | null;
  status: "RUNNING" | "SUCCEEDED" | "FAILED";
  error_category:
    | "TIMEOUT"
    | "REFUSAL"
    | "MALFORMED_OUTPUT"
    | "VALIDATION"
    | "PROVIDER"
    | "NOT_CONFIGURED"
    | null;
  error_code: string | null;
  error_message: string | null;
  request_json: Record<string, unknown>;
  response_json: Record<string, unknown> | null;
  started_at: string;
  completed_at: string | null;
};

export type ArtifactDependency = {
  id: string;
  artifact_version_id: string;
  depends_on_artifact_version_id: string;
  dependency_type: string;
  created_at: string;
};

export type TraceabilityRow = {
  acceptance_criterion_id: string;
  acceptance_criterion: string;
  requirement_ids: string[];
  plan_step_ids: string[];
  task_ids: string[];
};

export type Traceability = {
  brief_version_id: string;
  specification_version_id: string;
  plan_version_id: string;
  task_version_id: string;
  complete: boolean;
  rows: TraceabilityRow[];
};
