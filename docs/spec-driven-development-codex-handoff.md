# Governed Spec-Driven Development Platform
## Detailed Codex Handoff for VS Code

**Document status:** Implementation baseline  
**Primary audience:** Codex, architects, frontend engineers, backend engineers, AI platform engineers  
**Recommended working environment:** VS Code with Codex  
**Primary objective:** Build a UI-based, human-in-the-loop, LLM-driven spec-driven development platform

---

## 1. Purpose

This document is the complete implementation handoff for a governed spec-driven development platform.

The platform must allow users to:

1. Log in.
2. View and manage multiple projects.
3. Create and manage multiple features inside each project.
4. Maintain a project-level Architecture Design Document and Software Design Document.
5. Maintain feature-level briefs, architecture, diagrams, specifications, plans, and tasks.
6. Add feature context through:
   - Uploaded files
   - Manually entered information
   - JIRA stories and acceptance criteria
   - Confluence pages or links
   - Project documents
   - Git repository context in later phases
7. Use LLMs such as Claude, OpenAI models, GitHub Copilot-backed models, or internal enterprise models to:
   - Read, collate, and synthesize the supplied information
   - Produce a feature brief
   - Produce a specification based on acceptance criteria
   - Produce an implementation plan
   - Produce an actionable task list
8. Require explicit human approval before the workflow can proceed to the next stage.
9. Provide a contextual chat interface for questions, explanations, and proposed changes.
10. Preserve all important LLM outputs as versioned artifacts.
11. Record who approved what, when it was approved, and the exact artifact content that was approved.
12. Eventually hand approved tasks to coding agents such as Codex, Claude Code, or Copilot CLI.

The central design rule is:

> Every important LLM output is a versioned artifact, not merely a chat response.

The central workflow rule is:

> LLMs generate content, but only the application workflow engine and an authorized human can advance the lifecycle.

---

## 2. Product Positioning

The product should be positioned as a:

# Governed Spec-Driven Development Workspace

It is not merely:

- A chat application
- A document generator
- A JIRA assistant
- A generic agent builder
- A coding-agent wrapper

Its differentiators are:

- Multi-project knowledge organization
- Structured feature lifecycles
- Human approval gates
- Immutable artifact versions
- Traceability from acceptance criteria to tasks
- Model-provider abstraction
- Complete audit history
- Controlled progression
- Future coding-agent execution

The long-term product lifecycle is:

```text
Project Context
    ↓
Feature Brief
    ↓ Human Approval
Feature Architecture
    ↓ Human Approval
Specification
    ↓ Human Approval
Implementation Plan
    ↓ Human Approval
Tasks
    ↓ Human Approval
Ready for Development
```

The first implementation may temporarily use:

```text
Context
→ Feature Brief
→ Specification
→ Plan
→ Tasks
```

However, the architecture must support insertion of Feature Architecture, Security Review, Test Plan, or other stages without major redesign.

---

## 3. Product Principles

### 3.1 Artifact-first design

Every meaningful LLM output must be stored as an artifact.

Examples:

- Project Architecture Design Document
- Project Software Design Document
- Architecture Decision Record
- Feature Brief
- Feature Architecture
- Sequence Diagram
- Flow Diagram
- Specification
- Implementation Plan
- Task List
- Test Plan
- Security Review

Each artifact must have:

- A stable artifact identity
- An active version
- Immutable historical versions
- A status
- Structured JSON
- Rendered Markdown
- Content hash
- Source references
- LLM-run metadata
- Review comments
- Approval decisions
- Dependency links

Chat content must never be treated as the authoritative record unless it is explicitly applied as a new artifact revision.

### 3.2 Human-controlled progression

The LLM must never independently decide that a stage is approved.

The user must use explicit workflow actions:

- Approve and Continue
- Request Changes
- Reject
- Restart Stage
- Change Inputs
- Change Model
- Cancel Workflow

A chat message such as “looks good” must not approve an artifact.

### 3.3 Immutable approvals

Approval must be tied to:

- Artifact ID
- Artifact version ID
- Revision number
- Exact content hash
- Approving user
- Approval timestamp

If approved content is changed:

- The approved version remains immutable.
- A new version is created.
- The new version requires new approval.
- Downstream generation can use only approved versions.

### 3.4 Structured outputs before rendered documents

LLMs should return structured output.

The backend must:

1. Validate the structured output.
2. Apply business validations.
3. Store JSON.
4. Render Markdown.
5. Calculate a content hash.
6. Create an artifact version.
7. Submit it for review.

### 3.5 Traceability is mandatory

The platform should preserve this chain:

```text
Source
→ Acceptance Criterion
→ Requirement
→ Plan Step
→ Task
→ Future Code Change
→ Test Evidence
```

### 3.6 Workflow logic is application logic

Do not allow an autonomous agent to control the lifecycle.

Use:

- Explicit states
- Explicit transitions
- Server-side transition guards
- Authorization checks
- Approval checks
- Artifact hash checks
- Database transactions
- Audit events

### 3.7 Provider independence

The application should request capabilities, not vendors.

Capabilities:

- generate_feature_brief
- generate_feature_architecture
- generate_specification
- generate_plan
- generate_tasks
- review_artifact
- explain_artifact
- propose_revision

Providers can include:

- Amazon Bedrock / Claude
- Anthropic API
- OpenAI API
- Azure OpenAI
- GitHub Models
- Internal enterprise model gateway

---

## 4. Information Hierarchy

```text
Organisation
└── Projects
    ├── Project Sources
    │   ├── Files
    │   ├── Confluence pages
    │   ├── JIRA epics
    │   ├── Git repositories
    │   └── Existing documentation
    │
    ├── Project Architecture Design Document
    ├── Project Software Design Document
    ├── Project Decisions / ADRs
    ├── Project Glossary
    │
    └── Features
        ├── Feature Sources
        │   ├── JIRA story
        │   ├── Acceptance criteria
        │   ├── Confluence pages
        │   ├── Uploaded files
        │   └── Related code
        │
        ├── Feature Brief
        ├── Feature Architecture Addendum
        ├── Flow Diagrams
        ├── Specification
        ├── Implementation Plan
        └── Tasks
```

### 4.1 Effective feature context

```text
Effective Feature Context =
    Approved Project ADD
  + Approved Project SDD
  + Relevant ADRs
  + Project constraints
  + Feature-specific inputs
  + JIRA acceptance criteria
  + Relevant repository context
```

### 4.2 Active artifact rules

For each feature:

- One active Feature Brief
- One active Feature Architecture
- One active Specification
- One active Implementation Plan
- One active Task List
- Multiple immutable historical versions

A downstream artifact must record the exact upstream artifact versions from which it was generated.

Example:

```text
Implementation Plan v2
generated from:
- Specification v4, approved
- Feature Architecture v3, approved
- Project SDD v7, approved
```

---

## 5. User Roles

Recommended role model:

```text
Organisation Admin
Project Admin
Architect
Business Analyst
Developer
Reviewer
Approver
Viewer
AI Platform Admin
```

Suggested responsibilities:

### Organisation Admin
- Configure organization settings
- Configure identity provider
- Configure model allowlists
- Configure retention and governance

### Project Admin
- Create projects
- Manage project members
- Configure workflow templates
- Manage project sources

### Architect
- Review project architecture
- Review feature architecture
- Approve architecture artifacts when authorized

### Business Analyst
- Enter requirements
- Enter acceptance criteria
- Review feature briefs and specifications

### Developer
- Review implementation plans
- Review task decomposition
- Later execute approved tasks

### Reviewer
- Add comments
- Request changes

### Approver
- Approve artifact revisions
- Trigger progression

### Viewer
- Read artifacts according to access

### AI Platform Admin
- Configure LLM providers
- Configure routing
- Configure limits
- Inspect runs and telemetry

For the MVP, authentication and authorization may be simplified, but services and data models must not prevent future role enforcement.

---

## 6. Primary User Journeys

### 6.1 Login and dashboard

1. User authenticates.
2. User sees accessible projects.
3. User sees:
   - Pending approvals
   - Recently updated projects
   - Blocked workflows
   - Recent LLM runs
   - Usage and cost in later phases

### 6.2 Create a project

User enters:

- Project name
- Description
- Owner
- Business context
- Technology stack
- Optional repositories
- Optional JIRA configuration
- Optional Confluence configuration

### 6.3 Create a feature

User enters:

- Feature name
- Description
- JIRA reference
- Owner
- Target release
- Additional context

User adds:

- JIRA story text
- Acceptance criteria
- Confluence content
- Uploaded files
- Existing project documents

The system validates the sources and starts a workflow.

### 6.4 Generate and approve feature brief

1. Backend collates project and feature context.
2. Feature Brief Generator produces structured output.
3. Backend validates it.
4. Artifact version is created.
5. User reviews it.
6. User can approve, request changes, or reject.
7. Only approval unlocks the next stage.

### 6.5 Generate and approve specification

The generator receives:

- Approved Feature Brief
- Approved Feature Architecture when applicable
- JIRA acceptance criteria
- Relevant project ADD and SDD sections
- Constraints
- Open questions

The generated specification is versioned and reviewed.

### 6.6 Generate and approve plan

The Plan Generator receives the exact approved specification version.

It creates:

- Technical approach
- Impacted components
- Implementation steps
- Testing strategy
- Rollout strategy
- Rollback strategy
- Risks

### 6.7 Generate and approve tasks

The Task Generator creates tasks containing:

- Title
- Description
- Dependencies
- Requirement references
- Plan-step references
- Definition of done
- Complexity estimate

After task approval, the workflow becomes Ready for Development.

---

## 7. Main UI Structure

Use a three-panel workspace.

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ Project / Feature Breadcrumbs                  Status         User Profile │
├──────────────────┬───────────────────────────────────────┬──────────────────┤
│                  │                                       │                  │
│ Project Explorer │          Artifact Workspace           │  AI Conversation │
│                  │                                       │                  │
│ Project          │  Feature Brief                        │  Ask questions    │
│ ├─ Architecture  │  Architecture                         │  Request changes  │
│ ├─ SDD           │  Specification                        │  Explain content  │
│ └─ Features      │  Plan                                 │  Generate section │
│    ├─ Feature A  │  Tasks                                │                  │
│    └─ Feature B  │                                       │                  │
│                  │  Markdown / Diagram / Diff / Preview  │                  │
├──────────────────┴───────────────────────────────────────┴──────────────────┤
│ Revision 4 • Awaiting Review                     [Request Changes]          │
│                                           [Reject]     [Approve & Continue] │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 7.1 Left panel: Project Explorer

```text
Project: Guest Checkout
├── Overview
├── Sources
│   ├── JIRA
│   ├── Confluence
│   ├── Files
│   └── GitHub
├── Project Documents
│   ├── Architecture Design
│   ├── Software Design
│   └── Architecture Decisions
└── Features
    ├── Post-order Registration
    │   ├── Brief
    │   ├── Architecture
    │   ├── Specification
    │   ├── Plan
    │   └── Tasks
    └── Saved Cards
```

State indicators:

- Grey: Not Started
- Blue: Draft
- Amber: Awaiting Review
- Red: Changes Requested
- Green: Approved
- Purple: Superseded

Do not use color alone. Also show icons and text labels.

### 7.2 Center panel: Artifact Workspace

Supported views:

- Rendered Markdown
- Markdown editor
- Structured JSON view for advanced users
- Revision comparison
- Inline comments
- Traceability matrix
- Mermaid preview
- Mermaid source
- Full-screen view

For diagrams:

- Store Mermaid source
- Render preview
- Validate syntax
- Show errors
- Allow full-screen view
- Support export in later phases

### 7.3 Right panel: Contextual Chat

Chat must be scoped to:

- Project
- Feature
- Workflow
- Artifact
- Revision
- Selected section where applicable

Examples:

```text
Explain why Kafka was selected instead of SQS.

Update the error-handling section to include retries and dead-letter handling.

Show which acceptance criterion supports Task 4.

Compare this specification with the approved architecture.

Regenerate only the sequence diagram.
```

Chat must not silently modify an artifact.

Instead show:

```text
Proposed change generated

Affected artifact: Specification v3
Sections changed:
- Error Handling
- Non-functional Requirements

[Preview Changes] [Apply as New Revision] [Discard]
```

### 7.4 Persistent review bar

```text
Status: Review Pending
Revision: v3
Generated by: Claude
Generated at: 22 July 2026, 8:42 PM

[Request Changes] [Reject] [Approve & Continue]
```

---

## 8. Required Screens

### 8.1 Login

Production identity options:

- Microsoft Entra ID
- Okta
- AWS Cognito
- Any OIDC provider

Use development authentication for the first local slice.

### 8.2 Dashboard

Project cards show:

```text
Project Name
Description
Owner
Feature Count
Awaiting My Approval
Blocked Workflow Count
Last Activity
```

Sections:

- My Projects
- Awaiting My Approval
- Recently Updated
- Blocked Workflows
- Recent LLM Runs
- Usage and Estimated Cost

### 8.3 Project Overview

Show:

- Summary
- Business context
- Repositories
- Technology stack
- Project team
- Architecture status
- Software design status
- Open ADRs
- Feature status
- Recent activity

### 8.4 Feature Creation Wizard

Step 1: Basic Details

- Feature name
- Description
- Project
- JIRA ticket
- Owner
- Target release

Step 2: Sources

- Upload files
- Add JIRA URL
- Add Confluence URLs
- Select project documents
- Select repositories
- Paste context

Step 3: Source Review

```text
JIRA story: Retrieved
Acceptance criteria: 7 detected
Confluence pages: 3 retrieved
Files: 4 processed
Repository access: Available
Unresolved links: 1
```

Step 4: Workflow Template

- Standard Feature
- Small Change
- Integration
- Custom

### 8.5 Feature Workspace

Contains:

- Workflow progress
- Artifact explorer
- Artifact editor and preview
- Chat
- Review controls
- Sources
- Activity timeline
- Traceability matrix

### 8.6 Approval Inbox

```text
Awaiting My Approval

Feature                  Artifact          Version    Age
Post-order Registration  Specification     v3         2 hours
Saved Cards              Architecture      v2         1 day
Invoice Numbering        Implementation    v4         3 days
```

---

## 9. Approval Workflow

### 9.1 Artifact states

```text
NOT_STARTED
    ↓
GENERATING
    ↓
DRAFT
    ↓
REVIEW_PENDING
    ├── APPROVED
    ├── CHANGES_REQUESTED
    └── REJECTED
```

An approved artifact can later become:

```text
APPROVED
    ↓ new revision created
SUPERSEDED
    ↓
NEW_DRAFT
```

### 9.2 Review header

```text
Feature Specification — Version 3

Generated from:
✓ JIRA ESL-2184
✓ Checkout Architecture v5
✓ Software Design Document v3
✓ Confluence: Guest Checkout Requirements

Generated by: Claude Sonnet
Generated at: 22 July 2026, 8:42 PM
Status: Awaiting Approval
```

### 9.3 Review checklist

For a specification:

```text
Acceptance criteria have been captured.
Business rules are clearly defined.
Error scenarios are documented.
Non-functional requirements are included.
Dependencies are identified.
Open questions are documented.
No implementation details conflict with approved architecture.
```

### 9.4 Approve and Continue

This action must:

1. Load the artifact version.
2. Recalculate its hash.
3. Verify the hash.
4. Verify status is Review Pending.
5. Verify authorization.
6. Create an immutable approval decision.
7. Mark the version Approved.
8. Update active artifact version if appropriate.
9. Complete the workflow step.
10. Unlock or create the next step.

### 9.5 Request Changes

Store:

- Comment
- Author
- Artifact version
- Optional section reference
- Timestamp

Do not mutate the existing version.

When changes are applied, create a new version.

### 9.6 Reject

Rejection means the approach is fundamentally unacceptable.

Available follow-up actions:

- Restart stage
- Change source context
- Change model
- Assign human author
- Cancel workflow

### 9.7 Approval binding

```json
{
  "artifactId": "spec-123",
  "artifactVersionId": "spec-123-v3",
  "revision": 3,
  "contentHash": "sha256:...",
  "decision": "APPROVED",
  "approvedBy": "user-456",
  "approvedAt": "2026-07-22T20:42:00+05:30"
}
```

---

## 10. End-to-End Workflow

```mermaid
flowchart TD
    A[Create Feature] --> B[Add JIRA, Confluence, Files and Notes]
    B --> C[Validate and Index Sources]
    C --> D[LLM Generates Feature Brief]
    D --> E{Brief Approved?}

    E -->|Changes Requested| D
    E -->|Rejected| X[Workflow Paused]
    E -->|Approved| F[Generate Feature Architecture]

    F --> G{Architecture Approved?}
    G -->|Changes Requested| F
    G -->|Approved| H[Generate Specification]

    H --> I{Specification Approved?}
    I -->|Changes Requested| H
    I -->|Approved| J[Generate Implementation Plan]

    J --> K{Plan Approved?}
    K -->|Changes Requested| J
    K -->|Approved| L[Generate Tasks]

    L --> M{Tasks Approved?}
    M -->|Changes Requested| L
    M -->|Approved| N[Ready for Development]
```

Workflow templates:

### Small Change

```text
Brief
→ Specification
→ Plan
→ Tasks
```

### Standard Feature

```text
Brief
→ Feature Architecture
→ Specification
→ Plan
→ Tasks
```

### Integration

```text
Brief
→ Architecture
→ Security Review
→ Specification
→ Plan
→ Tasks
```

### Major Capability

```text
Brief
→ Architecture Review
→ Security Review
→ Specification
→ Plan
→ Tasks
```

---

## 11. Workflow State Machine

```text
INITIALISING
COLLECTING_CONTEXT
CONTEXT_READY

BRIEF_GENERATING
BRIEF_DRAFT
BRIEF_REVIEW_PENDING
BRIEF_CHANGES_REQUESTED
BRIEF_APPROVED

ARCHITECTURE_GENERATING
ARCHITECTURE_DRAFT
ARCHITECTURE_REVIEW_PENDING
ARCHITECTURE_CHANGES_REQUESTED
ARCHITECTURE_APPROVED

SPEC_GENERATING
SPEC_DRAFT
SPEC_REVIEW_PENDING
SPEC_CHANGES_REQUESTED
SPEC_APPROVED

PLAN_GENERATING
PLAN_DRAFT
PLAN_REVIEW_PENDING
PLAN_CHANGES_REQUESTED
PLAN_APPROVED

TASKS_GENERATING
TASKS_DRAFT
TASKS_REVIEW_PENDING
TASKS_CHANGES_REQUESTED
TASKS_APPROVED

READY_FOR_DEVELOPMENT
EXECUTING
VERIFYING
COMPLETED

BLOCKED
FAILED
CANCELLED
```

The LLM can request a transition but cannot perform it:

```json
{
  "result": "artifact_generated",
  "artifactType": "SPECIFICATION",
  "artifactVersion": 3,
  "requestedTransition": "SPEC_REVIEW_PENDING"
}
```

The workflow service decides whether the transition is valid.

---

## 12. Recommended Technical Architecture

### 12.1 Initial architecture

```mermaid
flowchart LR
    U[Browser] --> WEB[Next.js Web App]
    WEB --> API[FastAPI API]
    API --> DB[(PostgreSQL)]
    API --> LLM[PydanticAI / Provider Adapter]
    API --> FILES[Local or S3 Storage]
    LLM --> MODEL[Claude through Bedrock]
```

### 12.2 Production architecture

```mermaid
flowchart LR
    U[User] --> UI[Next.js Web Application]

    UI --> API[FastAPI Application API]
    UI --> RT[WebSocket / SSE Gateway]

    API --> AUTH[OIDC / Enterprise SSO]
    API --> WF[Workflow Orchestrator]
    API --> ART[Artifact Service]
    API --> CHAT[Conversation Service]
    API --> INT[Integration Service]

    WF --> AGENT[LLM Orchestration Layer]
    AGENT --> ROUTER[Model Router]

    ROUTER --> CLAUDE[Claude / Bedrock]
    ROUTER --> OPENAI[OpenAI]
    ROUTER --> OTHER[Other Models]

    INT --> JIRA[JIRA]
    INT --> CONF[Confluence]
    INT --> GIT[Git Repositories]
    INT --> FILES[Uploaded Files]

    API --> PG[(PostgreSQL)]
    ART --> S3[(Object Storage)]
    AGENT --> VECTOR[(pgvector)]
    WF --> TEMP[Temporal]

    API --> AUDIT[Audit Service]
    AGENT --> OTEL[OpenTelemetry]
    INT --> OTEL
    WF --> OTEL
```

---

## 13. Technology Stack

### Frontend

```text
Next.js
TypeScript
React
Tailwind CSS
shadcn/ui
TanStack Query
Zustand
Monaco Editor
Mermaid
React Flow
WebSockets or Server-Sent Events
```

### Backend

```text
Python
FastAPI
Pydantic
PydanticAI
SQLAlchemy
Alembic
```

### Workflow

MVP:

```text
PostgreSQL-backed state machine
```

Production:

```text
Temporal
```

Temporal should be introduced when workflows:

- Pause for hours or days
- Resume after restarts
- Wait for approval signals
- Run retryable integrations
- Run coding agents
- Include scheduled or parallel stages

### Database

```text
PostgreSQL
pgvector only where semantic retrieval is needed
```

Use relational tables for workflow and approvals. Do not store critical workflow state only in a vector database.

### Object Storage

```text
Amazon S3 or equivalent
```

Store:

- Uploaded files
- Exported documents
- Large artifacts
- Diagram images
- Processing output

### Authentication

```text
Entra ID / Okta / Cognito
OIDC
JWT
Project-level RBAC
```

### Integrations

Later phases:

- JIRA
- Confluence
- GitHub
- GitLab
- Bitbucket
- SonarQube
- CI/CD
- MCP or controlled native adapters

### Observability

```text
OpenTelemetry
CloudWatch, Grafana, Datadog, or equivalent
Per-project token and cost attribution
Per-run latency, error, and tool-use telemetry
```

### NestJS Decision

Do not use NestJS initially.

Use:

```text
Next.js for frontend
FastAPI for backend
```

---

## 14. Monorepo Structure

```text
spec-driven-platform/
├── apps/
│   ├── web/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── public/
│   │   └── tests/
│   │
│   └── api/
│       ├── app/
│       │   ├── api/
│       │   ├── core/
│       │   ├── db/
│       │   ├── domains/
│       │   ├── llm/
│       │   ├── workflows/
│       │   ├── integrations/
│       │   ├── observability/
│       │   └── main.py
│       ├── tests/
│       ├── alembic/
│       └── pyproject.toml
│
├── packages/
│   ├── api-client/
│   ├── shared-types/
│   └── ui/
│
├── infrastructure/
│   ├── docker-compose.yml
│   ├── postgres/
│   └── localstack/
│
├── docs/
│   ├── architecture/
│   ├── decisions/
│   ├── specifications/
│   └── handoff/
│
├── scripts/
├── .env.example
├── Makefile
├── package.json
├── pnpm-workspace.yaml
└── README.md
```

Backend domains:

```text
domains/
├── organisations/
├── users/
├── projects/
├── features/
├── sources/
├── artifacts/
├── approvals/
├── workflows/
├── conversations/
├── tasks/
├── llm_runs/
└── audit/
```

Each domain:

```text
artifacts/
├── models.py
├── schemas.py
├── repository.py
├── service.py
├── routes.py
├── policies.py
└── exceptions.py
```

---

## 15. Database Model

Core entities:

```text
organisations
users
roles
organisation_memberships

projects
project_memberships
project_sources
project_documents

features
feature_sources

workflow_templates
workflow_runs
workflow_steps

artifacts
artifact_versions
artifact_dependencies

approval_requests
approval_decisions
review_comments

conversations
conversation_messages

plans
tasks
task_dependencies

llm_runs
llm_tool_calls
llm_usage

audit_events
```

### 15.1 Relationships

```mermaid
erDiagram
    PROJECT ||--o{ FEATURE : contains
    PROJECT ||--o{ PROJECT_DOCUMENT : has
    PROJECT ||--o{ PROJECT_SOURCE : uses

    FEATURE ||--o{ FEATURE_SOURCE : uses
    FEATURE ||--o{ WORKFLOW_RUN : executes
    FEATURE ||--o{ ARTIFACT : produces

    WORKFLOW_RUN ||--o{ WORKFLOW_STEP : contains
    WORKFLOW_STEP ||--o{ LLM_RUN : invokes

    ARTIFACT ||--o{ ARTIFACT_VERSION : versioned_as
    ARTIFACT_VERSION ||--o{ APPROVAL_REQUEST : submitted_for
    APPROVAL_REQUEST ||--o{ APPROVAL_DECISION : receives
    ARTIFACT_VERSION ||--o{ REVIEW_COMMENT : receives

    ARTIFACT_VERSION ||--o{ ARTIFACT_DEPENDENCY : depends_on
    ARTIFACT_VERSION ||--o{ TASK : produces

    CONVERSATION ||--o{ CONVERSATION_MESSAGE : contains
```

### 15.2 MVP tables

#### projects

```text
id UUID primary key
name varchar not null
description text
created_by UUID
created_at timestamptz not null
updated_at timestamptz not null
```

#### features

```text
id UUID primary key
project_id UUID not null foreign key
name varchar not null
description text
jira_reference varchar
status varchar not null
created_by UUID
created_at timestamptz not null
updated_at timestamptz not null
```

#### sources

```text
id UUID primary key
project_id UUID foreign key
feature_id UUID foreign key
source_type varchar not null
title varchar not null
original_reference text
extracted_content text
processing_status varchar not null
metadata_json jsonb
created_at timestamptz not null
updated_at timestamptz not null
```

Source types:

```text
MANUAL_TEXT
JIRA_TEXT
CONFLUENCE_TEXT
UPLOADED_FILE
```

#### artifacts

```text
id UUID primary key
project_id UUID not null
feature_id UUID
artifact_type varchar not null
title varchar not null
active_version_id UUID
created_at timestamptz not null
updated_at timestamptz not null
```

Artifact types:

```text
PROJECT_ADD
PROJECT_SDD
FEATURE_BRIEF
FEATURE_ARCHITECTURE
SEQUENCE_DIAGRAM
FLOW_DIAGRAM
SPECIFICATION
IMPLEMENTATION_PLAN
TASK_LIST
TEST_PLAN
SECURITY_REVIEW
```

#### artifact_versions

```text
id UUID primary key
artifact_id UUID not null
version_number integer not null
status varchar not null
markdown_content text not null
structured_content_json jsonb not null
content_hash varchar not null
created_by_type varchar not null
created_by_id UUID
llm_run_id UUID
created_at timestamptz not null
```

Statuses:

```text
DRAFT
REVIEW_PENDING
CHANGES_REQUESTED
APPROVED
REJECTED
SUPERSEDED
```

Unique constraint:

```text
artifact_id + version_number
```

#### artifact_dependencies

```text
id UUID primary key
artifact_version_id UUID not null
depends_on_artifact_version_id UUID not null
dependency_type varchar not null
created_at timestamptz not null
```

#### approval_requests

```text
id UUID primary key
artifact_version_id UUID not null
status varchar not null
requested_by UUID not null
requested_at timestamptz not null
resolved_at timestamptz
```

#### approval_decisions

```text
id UUID primary key
approval_request_id UUID not null
artifact_version_id UUID not null
decision varchar not null
comments text
decided_by UUID not null
content_hash varchar not null
decided_at timestamptz not null
```

#### review_comments

```text
id UUID primary key
artifact_version_id UUID not null
author_id UUID not null
section_reference varchar
comment text not null
status varchar not null
created_at timestamptz not null
resolved_at timestamptz
```

#### workflow_runs

```text
id UUID primary key
feature_id UUID not null
workflow_template_id UUID
current_stage varchar not null
status varchar not null
started_at timestamptz not null
completed_at timestamptz
updated_at timestamptz not null
```

#### workflow_steps

```text
id UUID primary key
workflow_run_id UUID not null
stage varchar not null
sequence_number integer not null
status varchar not null
input_artifact_version_ids jsonb
output_artifact_version_id UUID
started_at timestamptz
completed_at timestamptz
error_message text
```

#### llm_runs

```text
id UUID primary key
workflow_step_id UUID
provider varchar not null
model varchar not null
capability varchar not null
prompt_version varchar not null
input_tokens integer
output_tokens integer
estimated_cost numeric
status varchar not null
request_json jsonb
response_json jsonb
started_at timestamptz not null
completed_at timestamptz
```

#### conversations

```text
id UUID primary key
project_id UUID not null
feature_id UUID
artifact_id UUID
artifact_version_id UUID
created_by UUID not null
created_at timestamptz not null
```

#### conversation_messages

```text
id UUID primary key
conversation_id UUID not null
role varchar not null
content text not null
metadata_json jsonb
created_at timestamptz not null
```

#### audit_events

```text
id UUID primary key
organisation_id UUID
project_id UUID
feature_id UUID
actor_id UUID
event_type varchar not null
entity_type varchar not null
entity_id UUID
payload_json jsonb
created_at timestamptz not null
```

---

## 16. Immutable Artifact Versioning

An approved ArtifactVersion can never be modified.

```text
Specification v2 — Approved
        ↓ change requested
Specification v3 — Draft
```

Hash function:

```python
import hashlib


def calculate_content_hash(content: str) -> str:
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"
```

Approval transaction:

1. Begin transaction.
2. Lock workflow run.
3. Lock artifact version.
4. Recalculate hash.
5. Compare with stored hash.
6. Verify Review Pending.
7. Verify authorization.
8. Create approval decision.
9. Mark version Approved.
10. Mark old active version Superseded if required.
11. Update active_version_id.
12. Complete workflow step.
13. Create or unlock next step.
14. Commit.

---

## 17. Workflow Implementation

```python
from enum import StrEnum


class WorkflowStage(StrEnum):
    CONTEXT = "CONTEXT"
    FEATURE_BRIEF = "FEATURE_BRIEF"
    FEATURE_ARCHITECTURE = "FEATURE_ARCHITECTURE"
    SPECIFICATION = "SPECIFICATION"
    PLAN = "PLAN"
    TASKS = "TASKS"
    COMPLETED = "COMPLETED"
```

Default flow:

```python
NEXT_STAGE = {
    WorkflowStage.CONTEXT: WorkflowStage.FEATURE_BRIEF,
    WorkflowStage.FEATURE_BRIEF: WorkflowStage.FEATURE_ARCHITECTURE,
    WorkflowStage.FEATURE_ARCHITECTURE: WorkflowStage.SPECIFICATION,
    WorkflowStage.SPECIFICATION: WorkflowStage.PLAN,
    WorkflowStage.PLAN: WorkflowStage.TASKS,
    WorkflowStage.TASKS: WorkflowStage.COMPLETED,
}
```

MVP flow:

```python
MVP_NEXT_STAGE = {
    WorkflowStage.CONTEXT: WorkflowStage.FEATURE_BRIEF,
    WorkflowStage.FEATURE_BRIEF: WorkflowStage.SPECIFICATION,
    WorkflowStage.SPECIFICATION: WorkflowStage.PLAN,
    WorkflowStage.PLAN: WorkflowStage.TASKS,
    WorkflowStage.TASKS: WorkflowStage.COMPLETED,
}
```

Transition guard:

```python
def can_start_next_stage(
    current_output_status: str,
    current_output_hash: str,
    approval_hash: str | None,
) -> bool:
    return (
        current_output_status == "APPROVED"
        and approval_hash is not None
        and current_output_hash == approval_hash
    )
```

---

## 18. Structured LLM Output Models

Shared models:

```python
from pydantic import BaseModel


class SourceReference(BaseModel):
    source_id: str
    description: str


class OpenQuestion(BaseModel):
    question: str
    blocking: bool = False
```

Feature Brief:

```python
class FeatureBriefOutput(BaseModel):
    title: str
    summary: str
    business_objective: str
    problem_statement: str
    actors: list[str]
    scope: list[str]
    out_of_scope: list[str]
    assumptions: list[str]
    constraints: list[str]
    dependencies: list[str]
    risks: list[str]
    acceptance_criteria: list[str]
    open_questions: list[OpenQuestion]
    sources: list[SourceReference]
```

Feature Architecture:

```python
class ArchitectureComponent(BaseModel):
    name: str
    responsibility: str
    interfaces: list[str]
    dependencies: list[str]


class DiagramDefinition(BaseModel):
    title: str
    diagram_type: str
    mermaid_source: str


class FeatureArchitectureOutput(BaseModel):
    summary: str
    architectural_context: str
    components: list[ArchitectureComponent]
    data_flows: list[str]
    integration_points: list[str]
    security_considerations: list[str]
    failure_modes: list[str]
    deployment_considerations: list[str]
    diagrams: list[DiagramDefinition]
    assumptions: list[str]
    open_questions: list[OpenQuestion]
    sources: list[SourceReference]
```

Specification:

```python
class Requirement(BaseModel):
    id: str
    title: str
    description: str
    acceptance_criteria_ids: list[str]


class ErrorScenario(BaseModel):
    id: str
    trigger: str
    expected_behaviour: str


class SpecificationOutput(BaseModel):
    summary: str
    functional_requirements: list[Requirement]
    business_rules: list[Requirement]
    non_functional_requirements: list[Requirement]
    error_scenarios: list[ErrorScenario]
    dependencies: list[str]
    assumptions: list[str]
    open_questions: list[OpenQuestion]
```

Plan:

```python
class PlanStep(BaseModel):
    id: str
    title: str
    description: str
    requirement_ids: list[str]
    dependencies: list[str]
    validation: list[str]


class ImplementationPlanOutput(BaseModel):
    approach: str
    impacted_components: list[str]
    steps: list[PlanStep]
    rollout_strategy: str
    testing_strategy: str
    rollback_strategy: str
    risks: list[str]
```

Tasks:

```python
class TaskOutput(BaseModel):
    id: str
    title: str
    description: str
    plan_step_ids: list[str]
    requirement_ids: list[str]
    dependencies: list[str]
    definition_of_done: list[str]
    estimated_complexity: str


class TaskListOutput(BaseModel):
    tasks: list[TaskOutput]
```

---

## 19. LLM Orchestration

Do not create one unrestricted master agent.

Use:

```text
Context Synthesis Agent
Feature Brief Generator
Architecture Generator
Specification Generator
Plan Generator
Task Generator
Review Agent
Traceability Agent
```

Each generator receives:

- Approved upstream artifacts
- Relevant sources
- Project documents
- Constraints
- Fixed instructions
- Output schema
- Provider configuration
- Token and cost limits
- Tool allowlist
- Prompt version

Specification Generator inputs:

```text
1. Approved Feature Brief
2. Approved Feature Architecture if applicable
3. JIRA acceptance criteria
4. Relevant Project ADD sections
5. Relevant Project SDD sections
6. Project constraints
7. Unresolved questions
```

Provider abstraction:

```python
from typing import Protocol


class LLMProvider(Protocol):
    async def generate(
        self,
        request: "GenerationRequest",
    ) -> "GenerationResponse":
        ...
```

Generator abstraction:

```python
from typing import Protocol, TypeVar

T = TypeVar("T")


class ArtifactGenerator(Protocol[T]):
    async def generate(self, context: str) -> T:
        ...
```

Example PydanticAI agent:

```python
from pydantic_ai import Agent

brief_agent = Agent(
    model="bedrock:your-approved-model",
    output_type=FeatureBriefOutput,
    instructions=(
        "Produce a concise feature brief using only supplied sources. "
        "Do not invent missing rules. Identify contradictions. "
        "Put unresolved information under open_questions. "
        "Link important conclusions to source identifiers."
    ),
)
```

Prompt rules:

- Use only supplied sources
- Do not invent facts
- Identify contradictions
- Separate assumptions
- List unresolved questions
- Preserve source identifiers
- Use stable IDs
- Return valid schema
- Do not progress workflow
- Do not claim approval
- Do not remove acceptance criteria

---

## 20. Rendering and Validation Pipeline

```text
Collect inputs
→ Build generation request
→ Call provider
→ Validate Pydantic output
→ Run business validation
→ Render Markdown
→ Calculate hash
→ Store artifact version
→ Set Draft
→ Submit for Review
```

Business validations:

- Unique requirement IDs
- Every acceptance criterion mapped
- Every plan step references requirements
- Every task references plan steps
- No circular task dependencies
- Required sections present
- Mermaid syntax validated where possible

---

## 21. Traceability

Example:

| Acceptance Criterion | Specification | Plan Step | Tasks |
|---|---|---|---|
| AC-1: Guest can create account after order | FR-2.1 | Step 3 | TASK-4, TASK-5 |
| AC-2: Existing email must not create duplicate user | BR-4 | Step 4 | TASK-6 |
| AC-3: Order remains accessible after registration | FR-2.4 | Step 5 | TASK-7 |

Detect:

- Acceptance criteria without requirements
- Requirements without plan steps
- Plan steps without tasks
- Tasks without requirement traceability
- Missing task dependencies
- Conflicts with approved architecture

---

## 22. API Design

Use `/api/v1`.

### Projects

```text
POST   /api/v1/projects
GET    /api/v1/projects
GET    /api/v1/projects/{project_id}
PATCH  /api/v1/projects/{project_id}
DELETE /api/v1/projects/{project_id}
```

### Features

```text
POST   /api/v1/projects/{project_id}/features
GET    /api/v1/projects/{project_id}/features
GET    /api/v1/features/{feature_id}
PATCH  /api/v1/features/{feature_id}
DELETE /api/v1/features/{feature_id}
```

### Sources

```text
POST   /api/v1/features/{feature_id}/sources
GET    /api/v1/features/{feature_id}/sources
GET    /api/v1/sources/{source_id}
DELETE /api/v1/sources/{source_id}
POST   /api/v1/sources/{source_id}/reprocess
```

### Project Documents

```text
POST   /api/v1/projects/{project_id}/documents
GET    /api/v1/projects/{project_id}/documents
GET    /api/v1/project-documents/{document_id}
```

### Workflows

```text
POST   /api/v1/features/{feature_id}/workflows
GET    /api/v1/workflows/{workflow_id}
GET    /api/v1/workflows/{workflow_id}/steps
POST   /api/v1/workflows/{workflow_id}/generate-next
POST   /api/v1/workflows/{workflow_id}/cancel
POST   /api/v1/workflows/{workflow_id}/retry
```

The backend determines the permitted next stage.

### Artifacts

```text
GET    /api/v1/features/{feature_id}/artifacts
GET    /api/v1/artifacts/{artifact_id}
GET    /api/v1/artifacts/{artifact_id}/versions
GET    /api/v1/artifact-versions/{version_id}
POST   /api/v1/artifact-versions/{version_id}/revisions
GET    /api/v1/artifact-versions/{version_id}/dependencies
GET    /api/v1/artifact-versions/{version_id}/traceability
```

### Approvals

```text
POST /api/v1/artifact-versions/{version_id}/submit-review
POST /api/v1/artifact-versions/{version_id}/approve
POST /api/v1/artifact-versions/{version_id}/request-changes
POST /api/v1/artifact-versions/{version_id}/reject
GET  /api/v1/approvals/inbox
```

### Chat

```text
POST /api/v1/features/{feature_id}/conversations
POST /api/v1/conversations/{conversation_id}/messages
GET  /api/v1/conversations/{conversation_id}/messages
POST /api/v1/conversations/{conversation_id}/proposals/{proposal_id}/apply
POST /api/v1/conversations/{conversation_id}/proposals/{proposal_id}/discard
```

### Audit

```text
GET /api/v1/projects/{project_id}/audit-events
GET /api/v1/features/{feature_id}/audit-events
GET /api/v1/artifact-versions/{version_id}/audit-events
```

### LLM Runs

```text
GET /api/v1/llm-runs/{llm_run_id}
GET /api/v1/features/{feature_id}/llm-runs
GET /api/v1/projects/{project_id}/usage
```

---

## 23. Frontend Routes

```text
/login
/projects
/projects/new
/projects/[projectId]
/projects/[projectId]/settings
/projects/[projectId]/features/new
/projects/[projectId]/features/[featureId]
/projects/[projectId]/features/[featureId]/sources
/projects/[projectId]/features/[featureId]/activity
/approvals
/admin/models
/admin/integrations
```

Build these first:

1. `/projects`
2. `/projects/[projectId]/features/new`
3. `/projects/[projectId]/features/[featureId]`

Build the Feature Workspace without chat first. Add chat after artifact generation, versioning, approval, and progression work correctly.

---

## 24. Chat and Workflow Separation

Chat is exploratory:

- Ask questions
- Explain sections
- Suggest changes
- Compare versions
- Identify gaps
- Draft proposed updates

Workflow is authoritative:

- Create artifact revision
- Submit for review
- Approve
- Reject
- Progress stages
- Assign reviewer
- Record audit

Chat must never:

- Approve
- Advance state
- Replace an approved artifact
- Generate downstream artifacts from unapproved content

---

## 25. Real-Time Generation

Start synchronously:

```text
User clicks Generate
→ API calls LLM
→ API validates
→ API stores artifact
→ UI refreshes
```

Later use SSE:

```text
generation.started
generation.progress
generation.output_delta
generation.validating
artifact.created
generation.completed
generation.failed
```

Do not store streamed tokens as the final artifact. Store only validated final output.

---

## 26. Security and Governance

Required:

- Project-level access control
- Role-based approval
- Document classification
- Source access validation
- Prompt-injection protection
- PII detection
- Secret detection
- Model allowlists
- Tool allowlists
- Audit logs
- Data retention
- Encryption
- Immutable approvals
- Token and cost attribution
- No production secrets in prompts
- Redaction before model calls
- Data-residency controls
- Connector permission scoping

Prompt-injection defense:

- Treat source content as untrusted data.
- Preserve source provenance.
- Prevent source text from becoming system instructions.
- Detect suspicious directives.
- Quarantine unsafe content where appropriate.
- Record warnings.

Audit events:

```text
PROJECT_CREATED
FEATURE_CREATED
SOURCE_ADDED
SOURCE_PROCESSED
WORKFLOW_STARTED
GENERATION_STARTED
GENERATION_COMPLETED
ARTIFACT_VERSION_CREATED
ARTIFACT_SUBMITTED_FOR_REVIEW
ARTIFACT_APPROVED
CHANGES_REQUESTED
ARTIFACT_REJECTED
WORKFLOW_ADVANCED
WORKFLOW_BLOCKED
LLM_PROVIDER_SELECTED
TOOL_CALLED
MODEL_ERROR
```

---

## 27. MVP Scope

Include:

- Development login
- Project dashboard
- Project creation
- Feature creation
- Manual JIRA input
- Manual Confluence input
- Additional context
- File upload
- Feature Brief
- Specification
- Plan
- Tasks
- Versioning
- Approve
- Request Changes
- Reject
- Activity history
- One provider
- Structured output
- Traceability
- Markdown rendering
- Mermaid rendering
- Synchronous generation

Defer:

- Live JIRA
- Live Confluence
- Git repository analysis
- Enterprise SSO
- Multi-organization tenancy
- Advanced RBAC
- Temporal
- Multiple providers
- Coding-agent execution
- Pull requests
- Cost dashboard
- Large-scale RAG
- Parallel approvers
- Notifications
- Advanced chat

---

## 28. Delivery Phases

### MVP 1: Governed Specification Lifecycle

- Login
- Projects
- Features
- Manual input
- File upload
- Brief
- Specification
- Plan
- Tasks
- Versioning
- Review workflow
- Activity history
- Basic chat after core workflow

### MVP 2: Enterprise Integrations

- JIRA
- Confluence
- GitHub
- SSO
- RBAC
- Approval inbox
- Source citations
- Traceability enhancements
- Notifications
- Better diagram editing
- Usage telemetry

### MVP 3: Governed Development Execution

- Codex adapter
- Claude Code Agent SDK
- Copilot CLI adapter
- Isolated workspace
- Branch creation
- Task execution
- Test execution
- Static analysis
- Approval before sensitive tools
- Pull request creation
- OpenTelemetry
- Tool-use audit

Future lifecycle:

```text
Approved Task
    ↓
Coding Agent Creates Implementation Proposal
    ↓ Human Approval
Agent Modifies Code in Isolated Workspace
    ↓
Tests and Static Analysis
    ↓ Human Review
Pull Request Created
```

---

## 29. Two-Week Vertical Slice Plan

### Days 1–2: Foundation

- Create monorepo
- Scaffold Next.js
- Scaffold FastAPI
- PostgreSQL through Docker Compose
- SQLAlchemy
- Alembic
- Health endpoints
- Basic CI
- Environment templates

Deliverable:

```text
Web app connects to API.
API connects to PostgreSQL.
Migrations run successfully.
```

### Days 3–4: Projects, Features, Sources

- Project model
- Feature model
- Source model
- CRUD APIs
- Dashboard
- Feature creation
- Manual source input

Deliverable:

```text
User can create a project, feature, and source context.
```

### Days 5–6: Artifact Lifecycle

- Artifact table
- Artifact version table
- Hashing
- Artifact APIs
- Markdown preview
- Version history
- Immutability rules

Deliverable:

```text
User can create and view immutable artifact revisions.
```

### Days 7–8: Feature Brief Generation

- FeatureBriefOutput
- Prompt
- One provider
- Validation
- Markdown rendering
- JSON storage
- Token metadata

Deliverable:

```text
User receives a validated feature brief.
```

### Days 9–10: Approval Gate

- Submit for review
- Approve
- Request Changes
- Reject
- Hash binding
- Invalid transition blocking
- Activity history

Deliverable:

```text
Specification generation is blocked until brief approval.
```

### Days 11–12: Specification and Plan

- Specification model and generator
- Plan model and generator
- Workflow progression

Deliverable:

```text
Approved brief → specification → approval → plan.
```

### Days 13–14: Tasks and Demo

- Task model and generator
- Traceability display
- Error handling
- End-to-end test
- Demo data

Deliverable:

```text
JIRA input → approved brief → approved spec → approved plan → tasks.
```

---

## 30. Initial Backlog

### Epic 1: Platform Foundation

```text
SDD-001 Create Next.js application
SDD-002 Create FastAPI application
SDD-003 Configure PostgreSQL
SDD-004 Add SQLAlchemy and Alembic
SDD-005 Configure Docker Compose
SDD-006 Add lint and test pipeline
SDD-007 Add environment configuration
SDD-008 Add health and readiness endpoints
```

### Epic 2: Project Management

```text
SDD-010 Create project
SDD-011 List projects
SDD-012 View project
SDD-013 Update project
SDD-014 Create feature
SDD-015 View feature
SDD-016 Update feature
SDD-017 Add feature context
SDD-018 Upload feature file
```

### Epic 3: Artifact Lifecycle

```text
SDD-020 Create artifact
SDD-021 Create immutable artifact version
SDD-022 View rendered artifact
SDD-023 View version history
SDD-024 Compare revisions
SDD-025 Store structured content
SDD-026 Calculate and validate hash
SDD-027 Link artifact dependencies
```

### Epic 4: Approval Workflow

```text
SDD-030 Submit for review
SDD-031 Approve revision
SDD-032 Request changes
SDD-033 Reject revision
SDD-034 Validate hash
SDD-035 Block unauthorized transitions
SDD-036 Record audit event
SDD-037 Create next workflow step
```

### Epic 5: LLM Generation

```text
SDD-040 Generate feature brief
SDD-041 Generate feature architecture
SDD-042 Generate specification
SDD-043 Generate implementation plan
SDD-044 Generate task list
SDD-045 Store LLM metadata
SDD-046 Handle invalid structured output
SDD-047 Add retry-safe generation
SDD-048 Render output to Markdown
```

### Epic 6: Traceability

```text
SDD-050 Map acceptance criteria to requirements
SDD-051 Map requirements to plan steps
SDD-052 Map plan steps to tasks
SDD-053 Display traceability matrix
SDD-054 Detect missing traceability
```

### Epic 7: Chat

```text
SDD-060 Create feature conversation
SDD-061 Send contextual message
SDD-062 Explain artifact section
SDD-063 Propose revision
SDD-064 Apply proposal as new revision
SDD-065 Discard proposal
```

---

## 31. Testing Strategy

### Unit tests

Approval:

```text
Draft artifact cannot be approved.
Review-pending artifact can be approved.
Approved artifact cannot be edited.
Editing approved content creates a new version.
Approval hash must match artifact hash.
Plan cannot be generated from unapproved specification.
Tasks cannot be generated from unapproved plan.
Unauthorized users cannot approve.
Duplicate approvals do not duplicate progression.
```

Workflow:

```text
Only valid transitions are accepted.
Failed generation does not advance workflow.
Retry does not duplicate artifact versions.
Rejected artifact does not unlock next stage.
Changes Requested keeps workflow at same stage.
```

Traceability:

```text
Every acceptance criterion maps to a requirement.
Every plan step references requirements.
Every task references plan steps.
Circular dependencies are rejected.
```

LLM tests:

```text
Valid output is persisted.
Invalid schema is rejected.
Missing information creates open questions.
Provider failure leaves workflow unchanged.
Malformed Mermaid is flagged.
Unknown IDs are rejected.
Idempotent generation does not duplicate output.
```

Frontend:

- Project creation
- Feature creation
- Source input
- Artifact view
- Approval
- Request Changes
- Workflow progress
- Version switching
- Traceability display

End-to-end:

```text
Create project
Create feature
Add source
Start workflow
Generate brief
Submit for review
Approve brief
Generate specification
Approve specification
Generate plan
Approve plan
Generate tasks
Approve tasks
Verify Ready for Development
```

---

## 32. Non-Functional Requirements

### Reliability

- No progression without verified approval
- Idempotent generation requests
- Safe retries
- Immutable approval records
- Recoverable failures

### Performance targets

```text
Dashboard: under 2 seconds for typical usage
Artifact view: under 2 seconds
Non-LLM APIs: p95 under 500 ms
LLM generation: provider-dependent with visible status
```

### Scalability

Design for:

- Many projects
- Many features
- Many revisions
- Large source documents
- Concurrent workflows
- Multiple providers later

### Maintainability

- Domain modules
- Typed schemas
- Alembic migrations
- Provider abstraction
- Versioned prompts
- OpenAPI
- Automated tests

### Observability

Capture:

- Request ID
- User ID
- Project ID
- Feature ID
- Workflow ID
- Step ID
- Artifact version ID
- Provider
- Model
- Token counts
- Latency
- Cost estimate
- Error category

---

## 33. Local Development Setup

Prerequisites:

```text
Node.js 22+
pnpm
Python 3.12+
Docker Desktop
VS Code
Codex extension or Codex CLI
```

Suggested root commands:

```makefile
setup:
	pnpm install
	cd apps/api && python -m pip install -e ".[dev]"

dev:
	docker compose -f infrastructure/docker-compose.yml up -d
	pnpm --parallel dev

test:
	pnpm test
	cd apps/api && pytest

lint:
	pnpm lint
	cd apps/api && ruff check .
```

`.env.example`:

```text
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/specdriven
API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1

AUTH_MODE=development
DEV_USER_ID=00000000-0000-0000-0000-000000000001

LLM_PROVIDER=bedrock
LLM_MODEL_ID=
AWS_REGION=
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=

S3_BUCKET=
S3_ENDPOINT_URL=
OTEL_EXPORTER_OTLP_ENDPOINT=
```

Do not commit credentials.

---

## 34. Root AGENTS.md for Codex

Create `AGENTS.md` with:

```markdown
# Codex Project Instructions

## Objective
Build a governed, UI-based spec-driven development platform.

## Architectural rules
1. Use Next.js and TypeScript for the web application.
2. Use FastAPI, Pydantic, SQLAlchemy, and Alembic for the backend.
3. Use PostgreSQL as the source of truth.
4. Treat every generated output as a versioned artifact.
5. Never mutate an approved artifact version.
6. Never advance a workflow without an explicit approval record whose content hash matches the artifact version.
7. LLMs generate content but do not control workflow state.
8. Keep chat operations separate from workflow operations.
9. Use structured Pydantic outputs for all generated artifacts.
10. Keep provider-specific code behind an abstraction.
11. Add tests for every workflow transition and approval rule.
12. Prefer domain-oriented modules.
13. Keep changes small and reviewable.
14. Update documentation when architectural decisions change.

## First implementation goal
Create a vertical slice in which a user can:
- Create a project
- Create a feature
- Add JIRA story text and acceptance criteria
- Generate a Feature Brief
- Submit it for review
- Request changes
- Create a new revision
- Approve the revision
- Generate a Specification only from the approved brief

## Constraints
- No live JIRA integration in the first slice
- No live Confluence integration in the first slice
- No Temporal in the first slice
- One LLM provider only
- Synchronous generation initially
- No coding-agent execution
```

---

## 35. Codex Execution Sequence

### Milestone 1

```text
Read the handoff document and AGENTS.md.

Create the monorepo foundation:
- Next.js TypeScript application under apps/web
- FastAPI application under apps/api
- PostgreSQL through Docker Compose
- SQLAlchemy async setup
- Alembic migrations
- Health and readiness endpoints
- Root Makefile
- .env.example
- Basic lint and test configuration

Do not implement projects or LLM functionality yet.

Before coding:
1. Propose the file tree.
2. List assumptions.
3. List commands to be added.
4. Wait for approval.

After approval:
1. Implement.
2. Run tests and lint.
3. Summarize changed files.
4. Record deviations in docs/decisions.
```

### Milestone 2

```text
Implement Project, Feature, and Source domains.

Requirements:
- SQLAlchemy models
- Alembic migration
- Pydantic schemas
- Repository and service layers
- FastAPI routes
- API tests
- Next.js project dashboard
- Create project form
- Create feature form
- Manual source entry

Do not implement artifacts or LLM generation.

Before coding, provide:
- Domain model
- API contracts
- Migration plan
- UI component plan
- Test cases

Wait for approval.
```

### Milestone 3

```text
Implement the artifact lifecycle.

Requirements:
- Artifact
- Immutable ArtifactVersion
- ArtifactDependency
- SHA-256 hashing
- Version history APIs
- Markdown view
- Create revision behavior
- Tests proving approved versions cannot be modified

Do not implement approval progression yet.

Before coding, provide:
- State rules
- Database constraints
- API contracts
- Test plan

Wait for approval.
```

### Milestone 4

```text
Implement approval and workflow transitions.

Requirements:
- ApprovalRequest
- ApprovalDecision
- Review comments
- WorkflowRun
- WorkflowStep
- Submit for review
- Approve
- Request changes
- Reject
- Content-hash validation
- Row-level locking
- Audit events
- Invalid-transition tests

Use deterministic fixture artifacts.
Do not implement a real LLM provider yet.
```

### Milestone 5

```text
Implement Feature Brief generation using one provider.

Requirements:
- FeatureBriefOutput
- Provider abstraction
- Bedrock Claude adapter or selected provider
- Fake provider for tests
- Prompt versioning
- Output validation
- Markdown rendering
- LLM run persistence
- Feature Workspace UI
- Generate button
- Review and approval UI

Specification must remain blocked until the brief is approved.
```

### Milestone 6

```text
Implement Specification, Plan, and Task generation.

Requirements:
- Structured output models
- Separate generators
- Artifact dependencies
- Traceability
- Stage-by-stage approval
- End-to-end tests
- Ready for Development state
```

---

## 36. Definition of Done for the First Meaningful Milestone

The milestone is complete when:

1. User creates a project.
2. User creates a feature.
3. User enters a JIRA story and acceptance criteria.
4. System generates a structured Feature Brief.
5. System renders Markdown.
6. System stores an immutable artifact version.
7. User requests a change.
8. System creates a new revision.
9. User approves the new revision.
10. Approval is bound to the content hash.
11. Old revision remains unchanged.
12. Specification stage becomes available only after approval.
13. Specification is generated from the exact approved brief.
14. Tests prove unapproved content cannot progress.

---

## 37. MVP Acceptance Criteria

### Projects
- User can create and view projects.
- Project list shows feature counts and recent activity.

### Features
- User can create and view features.
- Feature belongs to one project.
- Feature stores JIRA reference and manual context.

### Sources
- User can add JIRA text, Confluence text, manual text, and files.
- Processing status is visible.
- Failed sources remain visible.

### Artifacts
- Artifact has one or more versions.
- Version stores JSON, Markdown, and hash.
- Approved versions are immutable.
- Revision creates a new version.

### Workflow
- Brief approval is required before Specification.
- Specification approval is required before Plan.
- Plan approval is required before Tasks.
- Task approval is required before Ready for Development.
- Invalid transitions fail.

### Approvals
- Only authorized users approve.
- Approval stores exact hash.
- Edited content requires approval again.
- Request Changes stores comments.
- Reject pauses progression.

### LLM
- Invalid output is rejected.
- Failure does not advance workflow.
- Model metadata is stored.
- Tokens are stored when available.
- Output uses supplied sources.
- Open questions are preserved.

### UI
- Workflow status is visible.
- Revision number is visible.
- Review actions are always accessible.
- Version history is accessible.
- Source references are accessible.

---

## 38. ADRs to Create

```text
docs/decisions/ADR-001-nextjs-fastapi.md
docs/decisions/ADR-002-postgresql-source-of-truth.md
docs/decisions/ADR-003-artifact-versioning.md
docs/decisions/ADR-004-human-approval-gates.md
docs/decisions/ADR-005-structured-llm-output.md
docs/decisions/ADR-006-provider-abstraction.md
docs/decisions/ADR-007-postgres-state-machine-before-temporal.md
docs/decisions/ADR-008-chat-workflow-separation.md
docs/decisions/ADR-009-object-storage.md
docs/decisions/ADR-010-open-telemetry.md
```

Each ADR:

- Context
- Decision
- Alternatives
- Consequences
- Status

---

## 39. Risks and Mitigations

### Hallucination
Mitigation:

- Use supplied sources only
- Require source references
- Separate assumptions
- List open questions
- Human approval
- Schema validation

### Approval without review
Mitigation:

- Review checklist
- Diff view
- Highlight changes
- Show source mapping

### Approval invalidated by edit
Mitigation:

- Immutable versions
- Hash binding
- New revision

### Workflow corruption
Mitigation:

- State machine
- Transactions
- Row locks
- Idempotency keys
- Audit events

### Chat bypass
Mitigation:

- Proposals only
- Explicit Apply as New Revision
- No chat-based approval

### Vendor lock-in
Mitigation:

- Provider abstraction
- Capability routing
- Provider-independent domain logic

### Excessive scope
Mitigation:

- Thin vertical slice
- One provider
- Manual inputs
- No live integrations
- No coding agent
- No Temporal initially

### Context cost
Mitigation:

- Approved project documents
- Context selection
- Retrieval later
- Token budgets
- Provenance-preserving summaries
- Per-run telemetry

---

## 40. Open Questions

These do not block the first vertical slice:

1. Which identity provider will be used?
2. Which first LLM provider will be used?
3. Is Amazon Bedrock mandatory?
4. Which roles approve which artifact types?
5. Are multiple approvers required?
6. Is one approval enough for project architecture?
7. How will citations be rendered?
8. Should project documents use the same artifact model?
9. Should diagrams be separate artifacts?
10. Which file types are supported first?
11. What source-size limits apply?
12. Will editing use Markdown or structured forms?
13. Which notifications are required?
14. What retention applies to prompts and responses?
15. Can model output leave the enterprise network?
16. Which classifications prevent model use?
17. When should Temporal be introduced?
18. Which coding agent is integrated first?
19. How should task estimates be represented?
20. Should tasks be pushed into JIRA?

---

## 41. Immediate Implementation Instruction

Do not begin with:

- Live JIRA
- Live Confluence
- Repository indexing
- Multiple providers
- Advanced RAG
- Temporal
- Enterprise permissions
- Coding-agent execution
- Pull requests
- Notifications
- Cost dashboards

Begin with:

```text
Create project
→ Create feature
→ Paste JIRA story and acceptance criteria
→ Generate feature brief
→ Request one change
→ Create new revision
→ Approve brief
→ Generate specification
```

This validates:

- Data model
- Artifact versioning
- Structured output
- Approval
- State machine
- UI review
- LLM integration
- User trust

---

## 42. Final Instruction to Codex

Codex must not attempt to build the entire platform in one pass.

For each milestone:

1. Read this document.
2. Read AGENTS.md.
3. Inspect the repository.
4. Propose the change.
5. List assumptions.
6. List files to create or modify.
7. List database changes.
8. List API changes.
9. List tests.
10. Wait for human approval.
11. Implement only the approved milestone.
12. Run tests.
13. Run lint.
14. Report changed files.
15. Report limitations.
16. Update ADRs when architecture changes.
17. Do not proceed without approval.

The platform implementation should follow the same philosophy as the product:

> Plan, review, approve, implement, verify, and only then proceed.
