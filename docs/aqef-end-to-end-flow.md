# AQEF — End-to-End Evaluation Flow

## 1. Purpose

The Agent Quality Evaluation Framework (AQEF) evaluates agentic data-acquisition executions at three levels:

1. **Stage level** — did an individual stage execute correctly and produce an acceptable output?
2. **Agent level** — did the agent achieve its assigned objective using acceptable evidence and controls?
3. **Workflow level** — did the complete multi-agent workflow satisfy the user's request and platform-level requirements?

AQEF is separate from orchestration. Execution telemetry records what happened; evaluators determine whether the result was good enough; orchestration policies decide whether to continue, retry, fall back, or stop.

## 2. End-to-end architecture

```mermaid
flowchart TD
    A[User request] --> B[Workflow execution manager]
    B --> C[Create workflow execution context]
    C --> D[Agent orchestrator]
    D --> E[Start agent execution]
    E --> F[Create agent evaluation context]
    F --> G[Execute stage]
    G --> H[Capture stage telemetry and output]
    H --> I[Persist stage execution record]
    I --> J[Run stage evaluator]
    J --> K[Persist stage evaluation]
    K --> L{Stage quality acceptable?}
    L -->|Yes| M{More stages?}
    L -->|No| N[Apply orchestration policy]
    N -->|Retry permitted| G
    N -->|Fallback permitted| O[Run fallback path]
    N -->|Stop| P[Mark agent execution failed/degraded]
    O --> H
    M -->|Yes| G
    M -->|No| Q[Run agent evaluator]
    Q --> R[Persist agent evaluation]
    R --> S{More agents?}
    S -->|Yes| D
    S -->|No| T[Run workflow evaluator]
    T --> U[Persist workflow evaluation]
    U --> V[Publish final execution and quality report]
    P --> T
```

The diagram is a logical flow. Retry, fallback, and stop decisions are owned by the orchestrator/policy layer, not by the evaluator itself.

## 3. Evaluation levels

### 3.1 Stage-level evaluation

A stage is the smallest independently observable unit of agent work. Each stage has:

- A stable stage name and execution ID.
- Start/end timestamps and duration.
- Execution lifecycle status.
- Input/output references or safe summaries.
- Metrics relevant to the stage.
- Error information, if any.
- A fallback indicator and fallback reason, if applicable.
- A quality evaluation linked to the execution record.

A stage execution status describes runtime outcome. A stage quality status describes output quality. These must not be conflated.

Suggested execution lifecycle values:

- `pending`
- `running`
- `completed`
- `failed`
- `skipped`
- `timed_out`
- `cancelled`

Fallback should be represented separately (for example, `fallback_used: true`) rather than being treated as a successful terminal execution status. If a fallback stage is modelled as a separate stage, record it as its own execution.

Suggested quality values:

- `passed`
- `degraded`
- `failed`
- `not_applicable`
- `not_evaluated`

A `not_applicable` check is excluded from the score denominator. A `not_evaluated` check means evaluation could not be performed and should carry an explicit reason; it must not silently count as a pass.

### 3.2 Agent-level evaluation

The agent evaluator aggregates stage results and validates the agent's objective. It should assess:

- Objective completion.
- Required stage completion and ordering.
- Stage quality and critical stage failures.
- Output completeness and schema validity.
- Evidence coverage and provenance, where applicable.
- Policy and security compliance.
- Whether fallback or partial execution materially reduced confidence.

An agent can finish execution while failing its objective. For example, a discovery agent may complete its graph but discover zero candidate sources. Execution completion is not equivalent to objective success.

### 3.3 Workflow-level evaluation

The workflow evaluator aggregates agent evaluations and checks end-to-end requirements:

- All mandatory agents completed or had an approved skip condition.
- Cross-agent handoffs are valid and traceable.
- Required data was acquired, validated, and stored.
- Provenance and audit metadata are preserved end to end.
- No unresolved critical failures remain.
- The final response accurately communicates completeness, limitations, and confidence.

Workflow evaluation should not simply average agent scores. Mandatory workflow requirements and critical failures must be evaluated explicitly.

## 4. Discovery Agent example

The current Discovery Agent has four main stages.

| Stage | Responsibility | Example telemetry | Example quality checks |
|---|---|---|---|
| Planning | Create search plan and queries | configured model, actual planner, query count, fallback flag | query relevance, required identity fields considered, plan schema valid |
| Search | Find candidate sources | attempted/successful/failed queries, result count, provider errors | search provider worked, results parsed, source coverage |
| Acquisition | Fetch candidate sources | candidates, fetched count, failed count, fetch duration | fetch success, content captured, URL safety checks |
| Packaging | Produce normalized agent output | candidate count, document count, output schema | required fields present, provenance references intact |

Example: if the model planner fails but deterministic planning succeeds, the planning stage may be marked `completed` with `fallback_used: true`, and its quality may be `degraded`. The fallback reason must be visible. If search requests return HTTP success but the parser extracts zero results, search execution may be technically completed while its quality fails. A successful HTTP request alone is not evidence of successful discovery.

When there are no candidate sources, checks that require candidate metadata, authority signals, acquisition outcomes, or document provenance should be `not_applicable` where those checks genuinely cannot run. The primary discovery-coverage objective must still fail. This prevents irrelevant checks from unfairly lowering the score without hiding the actual objective failure.

## 5. Standard execution contract

A stage execution record should follow a consistent shape. The following is illustrative; references may be IDs or governed storage locations rather than raw content.

```json
{
  "workflow_execution_id": "wf-...",
  "agent_execution_id": "agent-...",
  "stage_execution_id": "stage-...",
  "agent_name": "discovery",
  "stage_name": "search",
  "execution_status": "completed",
  "started_at": "2026-12-31T09:00:00Z",
  "ended_at": "2026-12-31T09:00:02Z",
  "duration_ms": 2000,
  "fallback_used": false,
  "fallback_reason": null,
  "metrics": {
    "attempted_queries": 10,
    "successful_queries": 10,
    "failed_queries": 0,
    "candidate_count": 0
  },
  "error": null,
  "input_ref": "artifact://...",
  "output_ref": "artifact://..."
}
```

Use UTC timestamps and stable IDs. Do not persist secrets, access tokens, or unnecessary raw sensitive content in telemetry.

## 6. Standard evaluation contract

Each check should include a stable check ID, status, score, weight, criticality, evidence, and explanation.

```json
{
  "evaluation_id": "eval-...",
  "subject_type": "stage",
  "subject_execution_id": "stage-...",
  "evaluator_name": "discovery_search_evaluator",
  "evaluator_version": "0.2.0",
  "quality_status": "failed",
  "score": 0,
  "checks": [
    {
      "check_id": "search_results_parsed",
      "status": "failed",
      "score": 0,
      "weight": 10,
      "critical": true,
      "reason": "All queries completed without transport errors, but no results were parsed.",
      "evidence_refs": []
    }
  ],
  "critical_findings": [
    "No candidate sources were discovered."
  ],
  "evaluated_at": "2026-12-31T09:00:03Z"
}
```

## 7. Scoring and decision rules

For applicable checks, use a weighted normalized score:

`score = 100 × Σ(check_score × check_weight) / Σ(applicable_check_weight)`

The implementation may represent check scores on a 0–100 scale. Checks marked `not_applicable` are excluded from both numerator and denominator. Define explicit behavior for an evaluation with no applicable checks; it should not default to a pass.

Recommended decision rules:

1. A critical objective failure overrides a numerical score and produces a failed quality result.
2. Thresholds determine passed, conditional/degraded, or failed status only after critical checks are considered.
3. Missing telemetry should be reported as unknown/not evaluated, not inferred as success.
4. An evaluator returns findings and remediation suggestions. It does not itself perform retries.
5. The orchestrator applies retry/fallback/stop policies using retryability, attempt limits, deadlines, and idempotency constraints.

## 8. Persistence model

Use separate logical records so execution facts and evaluation conclusions remain independently queryable.

| Record | Purpose | Important relationships |
|---|---|---|
| `workflow_executions` | One end-to-end run | parent of agent executions |
| `agent_executions` | One agent run within a workflow | parent of stage executions |
| `stage_executions` | Runtime facts for each stage | linked to stage evaluations |
| `stage_evaluations` | Quality checks for a stage | references stage execution |
| `agent_evaluations` | Aggregated agent quality | references agent execution and stage evaluations |
| `workflow_evaluations` | End-to-end quality conclusion | references workflow execution and agent evaluations |

Store evaluator name/version, policy version, timestamps, score, status, findings, and evidence references. Preserve historical evaluations rather than overwriting them when evaluator logic changes. This enables re-evaluation with a newer evaluator version.

The current AQEF implementation persists agent evaluations in SQLite and embeds stage trace/evaluation details in the agent evaluation payload. Normalized stage execution and stage evaluation tables are a follow-on persistence improvement; the logical model above is the target design, not a claim that all tables already exist.

## 9. Failure classification and remediation

| Failure category | Example | Expected handling |
|---|---|---|
| Configuration | Model token missing | Record planner failure; use permitted fallback or stop according to policy |
| Provider/transport | Search connection timeout | Retry only if transient and within policy limits |
| Parsing | HTTP success but zero parsed results | Mark search quality failed; inspect response type/parser diagnostics |
| Coverage | No credible sources found | Agent objective fails; return explicit gap |
| Acquisition | Source fetch failed | Record per-source outcome; continue if policy allows partial acquisition |
| Provenance | Document has no evidence ID/source reference | Critical quality failure where provenance is mandatory |
| Schema | Agent output invalid | Fail stage/agent contract validation |
| Policy/security | Unsafe URL or unauthorized source | Block acquisition and record policy finding |

A failure should retain the responsible stage, error category, retryability, attempt count, and remediation hint.

## 10. Recommended implementation sequence

1. **Standardize contracts** for workflow, agent, stage execution, and evaluation records.
2. **Normalize persistence** for stage executions and stage evaluations while retaining backward compatibility with existing agent evaluation records.
3. Implement a reusable **stage evaluator interface** and shared scoring/critical-finding behavior.
4. Add **agent evaluators** for Discovery and subsequent agents.
5. Add the **workflow evaluator** and cross-agent handoff checks.
6. Add **orchestration policies** for bounded retries, fallback, and stop decisions.
7. Add dashboards and reports for execution status, quality status, score trends, failure categories, and evaluator versions.
8. Add tests for success, partial success, fallback, skipped/not-applicable checks, missing telemetry, critical failures, persistence, and re-evaluation.

## 11. Key design principles

- Execution status and quality status are separate dimensions.
- Evaluators assess; orchestrators decide and act.
- A completed agent can still fail its objective.
- Fallback is visible and measurable, never silently treated as normal model success.
- Not-applicable checks do not distort scores.
- Critical requirements cannot be hidden by a high average score.
- Evidence and provenance must be traceable from workflow to agent, stage, source, and acquired artifact.
- Evaluation results are versioned and reproducible.
