# Data Research Assistant — Platform Architecture and Full Design

**Status:** Target architecture / design proposal  
**Repository:** `puneet1983/research-assistant`  
**Target branch:** `main`  
**Scope:** Governed, agentic discovery and acquisition of public structured and unstructured company information.

## 1. Purpose

Data Research Assistant is an agentic data acquisition platform. Given a company name and jurisdiction, it discovers potential sources, assesses source legitimacy and relevance, acquires permitted public content, extracts structured information, validates the results, and stores evidence with provenance and audit history.

The platform is not fundamentally an investment recommendation or investor-analysis assistant. Financial and other domain-specific research can be use cases built on top of the acquisition capability.

## 2. Design principles

1. **Evidence before claims:** a search result is a lead, not a verified fact.
2. **Independent quality gates:** an agent cannot certify its own output. A separate evaluator assesses it.
3. **Human-resolvable ambiguity:** do not silently select between similarly named companies.
4. **Policy-aware acquisition:** do not bypass authentication, paywalls, robots restrictions, licensing, rate limits, or other access controls.
5. **Traceability by default:** retain source URL, acquisition time, content hash, execution ID, and transformation lineage where available.
6. **Bounded autonomy:** limit query counts, source counts, concurrency, retries, and execution time.
7. **Provider portability:** keep the LLM provider behind an interface; the initial implementation may use Hugging Face hosted inference, with a local provider as a future option.
8. **Failure transparency:** distinguish no results, provider failure, fetch failure, policy rejection, and evaluation failure.
9. **Composable agents:** each agent has a clear input/output contract and its own evaluation policy.
10. **Least privilege and untrusted input handling:** web content and model output are untrusted data.

## 3. Logical architecture

```mermaid
flowchart TD
    U[Gradio Workspace] --> O[Agent Orchestrator]
    O --> D[Discovery Agent]
    D --> DE[Discovery Evaluator]
    DE -->|Pass / Conditional| SV[Source Validation Agent]
    DE -->|Fail| DR[Remediation / Retry]
    SV --> SVE[Source Validation Evaluator]
    SVE --> AC[Acquisition Agent]
    AC --> ACE[Acquisition Evaluator]
    ACE --> EX[Extraction Agent]
    EX --> EXE[Extraction Evaluator]
    EXE --> VA[Data Validation Agent]
    VA --> VAE[Validation Evaluator]
    VAE --> PK[Packaging / Report Agent]
    PK --> PE[Packaging Evaluator]
    PE --> OUT[Validated Acquisition Result]
    DR --> O

    O --> LLM[LLM Provider Interface]
    D --> SEARCH[Authorized Search Provider]
    AC --> FETCH[Safe Retrieval Service]
    D --> EVIDENCE[Evidence Store]
    AC --> EVIDENCE
    EX --> EVIDENCE
    O --> AUDIT[Audit and Execution Store]
    DE --> EVAL[Evaluation Store]
    SVE --> EVAL
    ACE --> EVAL
    EXE --> EVAL
    VAE --> EVAL
    PE --> EVAL
```

The diagram describes the target architecture. Not every agent or service shown here should be interpreted as already implemented in the repository.

## 4. Platform components

### 4.1 User interface

The Gradio workspace is the user entry point. It should capture:
- Company name and optional identifiers.
- Jurisdiction.
- Requested data scope or discovery objective.
- Maximum source count and bounded execution settings.
- User clarification when company identity is ambiguous.

It should display the execution status, candidate sources, acquired evidence, company identity status, evaluation findings, warnings, and trace details. The UI should not present an unverified candidate as a verified company fact.

### 4.2 Agent orchestrator

The orchestrator:
- Creates an execution ID and normalized request.
- Invokes agents in dependency order.
- Passes only contract-compliant outputs downstream.
- Enforces evaluation decisions.
- Applies retry budgets and timeouts.
- Preserves partial results and failure reasons.
- Stops or requests user clarification when a critical gate fails.

The orchestrator owns control flow. Agents own their bounded task. Evaluators own quality assessment.

### 4.3 LLM provider interface

The provider interface isolates prompt execution from agent logic. Initial target: Hugging Face InferenceClient with the configured Qwen model. Provider configuration, timeout, token limits, and temperature should be externalized. Model output must be schema-validated and treated as untrusted.

If inference fails, deterministic fallback behavior may be used only where explicitly configured and disclosed in execution metadata. A fallback must not silently claim equivalent semantic quality.

### 4.4 Search service

Search is a provider abstraction. Search responses should preserve:
- Query and provider.
- Result title, URL, snippet, and provider metadata.
- Request and response timestamps.
- Provider status and error details.
- Result ordering where available.

The current DuckDuckGo HTML integration is a prototype. Production use requires a provider whose terms, licensing, reliability, and permitted use have been reviewed.

### 4.5 Safe retrieval service

Retrieval should:
- Validate URL scheme and destination.
- Defend against private, loopback, link-local, and reserved address access.
- Revalidate redirects and resolved addresses.
- Enforce content-type, response-size, timeout, and concurrency limits.
- Avoid executing active content.
- Record retrieval status and failure reason.
- Respect source access restrictions and applicable terms.

Production hardening should address DNS rebinding, redirect chains, proxy behavior, and network egress controls.

### 4.6 Evidence store

Evidence records should retain a stable evidence ID, source URL, source title, acquisition timestamp, content hash, content or controlled content reference, execution ID, and metadata. Evidence should be immutable or versioned so that later changes do not erase the original acquisition record.

Sensitive or licensed content requires retention and access controls appropriate to its source and permitted use.

### 4.7 Audit and observability

Capture structured events for:
- Execution started/completed/failed.
- Agent started/completed/failed.
- Search query and provider outcome.
- Fetch attempt and outcome.
- Evidence registration.
- Evaluation result and individual checks.
- Retry/remediation decisions.
- User clarification and final disposition.

Do not log secrets, access tokens, or unnecessary sensitive content.

## 5. Agent responsibilities and contracts

| Agent | Responsibility | Expected output |
|---|---|---|
| Discovery | Generate queries and identify candidate sources for the requested entity | Candidate sources, query trace, identity candidates, unresolved questions |
| Source Validation | Assess whether candidate sources are relevant, legitimate, accessible, and suitable | Accepted/rejected sources with reasons and authority assessment |
| Acquisition | Retrieve permitted content from accepted sources | Acquired documents, status, content metadata, evidence references |
| Extraction | Extract requested facts and fields from acquired material | Schema-conformant values linked to supporting evidence |
| Data Validation | Check consistency, completeness, plausibility, and conflicts | Validated, flagged, rejected, or unresolved fields |
| Packaging / Report | Assemble the acquisition result and traceable output | Final package, evidence index, limitations, evaluation summary |

These are target responsibilities. Existing repository functionality may cover only part of a responsibility; implementation status must be tracked separately.

## 6. End-to-end lifecycle

1. Validate and normalize the user request.
2. Create an execution ID and audit context.
3. Discover candidate sources.
4. Evaluate discovery output.
5. Validate source relevance, authority, and acquisition eligibility.
6. Evaluate source validation.
7. Acquire content from approved sources.
8. Evaluate acquisition completeness and integrity.
9. Extract fields and attach evidence references.
10. Evaluate extraction quality and schema compliance.
11. Validate field-level evidence, consistency, and conflicts.
12. Evaluate data validation.
13. Package accepted results, unresolved items, and provenance.
14. Evaluate package completeness and grounding.
15. Return the result with a clear status and execution trace.

A failed stage must not be silently treated as a successful empty result. The system should preserve partial output and identify the failed dependency.

## 7. Agent Quality and Evaluation Framework (AQEF)

AQEF is a shared platform capability with agent-specific evaluation policies.

### 7.1 Evaluation layers

- **Deterministic checks:** schema, required fields, counts, URL validity, evidence references, hashes, limits, and state transitions.
- **Semantic checks:** relevance, source meaning, identity match, and whether extracted content supports a claim. LLM judges may assist but cannot replace hard controls.
- **Outcome checks:** whether the agent fulfilled its stated business objective and met its acceptance criteria.
- **Policy checks:** access restrictions, safety, provenance, and other mandatory controls.

### 7.2 Evaluation lifecycle

```mermaid
flowchart TD
    A[Agent emits output and execution trace] --> B[Validate output contract]
    B --> C[Run deterministic checks]
    C --> D[Run semantic checks where applicable]
    D --> E[Run outcome and policy checks]
    E --> F[Aggregate scores and critical findings]
    F --> G{Decision}
    G -->|Pass| H[Accept and hand off]
    G -->|Conditional pass| I[Accept with warnings / restricted hand-off]
    G -->|Retryable fail| J[Return actionable feedback]
    J --> K{Retry budget available?}
    K -->|Yes| L[Remediation / rerun]
    L --> A
    K -->|No| M[Fail with partial result]
    G -->|Critical fail| N[Reject and stop or request human action]
```

### 7.3 Evaluation result contract

Each evaluator should return:
- Agent name and evaluator version.
- Execution ID and input/output references.
- Overall status: `passed`, `conditional_pass`, or `failed`.
- Score and threshold, if scoring is applicable.
- Individual check IDs, status, severity, score, and rationale.
- Critical findings and remediation suggestions.
- Retry recommendation and retryability.
- Timestamp and evaluator/model version.

Example:

```json
{
  "agent_name": "discovery_agent",
  "execution_id": "DISC-2026-001",
  "status": "failed",
  "score": 42,
  "threshold": 85,
  "checks": [
    {
      "check_id": "search_execution",
      "status": "passed",
      "severity": "info",
      "score": 10,
      "reason": "All planned queries returned a provider response."
    },
    {
      "check_id": "discovery_coverage",
      "status": "failed",
      "severity": "high",
      "score": 0,
      "reason": "No candidate sources were returned."
    }
  ],
  "retry_recommended": true
}
```

### 7.4 Decision policy

Initial proposed policy:
- 85–100: pass.
- 70–84: conditional pass, with warnings and downstream restrictions.
- Below 70: fail.
- Any critical policy or integrity failure: reject regardless of score.

Scores are configurable starting points, not universal truth. Calibrate thresholds against labeled test cases. Critical checks must never be averaged away by high scores elsewhere.

### 7.5 Independence and anti-circularity

The evaluator should receive the agent output, execution trace, and evidence references, not rely solely on the agent's self-reported success. Semantic evaluation should be grounded in the acquired source content. Where practical, use separate prompts, versioning, and model/provider configuration for evaluator behavior. Record evaluator uncertainty and do not fabricate a pass when evidence is insufficient.

## 8. Discovery Agent evaluation policy

Discovery-specific checks should cover:
- Input validity and jurisdiction handling.
- Search plan relevance and query diversity.
- Search provider execution and explicit provider errors.
- Candidate count and source-limit compliance.
- Candidate URL validity and deduplication.
- Company relevance and identity ambiguity.
- Source category and authority classification.
- Evidence traceability for any acquired material.
- Clear distinction between candidate, fetched, and verified sources.

A zero-candidate result is not automatically an agent failure. The evaluator must distinguish:
1. Provider unavailable or errored.
2. Provider responded successfully but returned no results.
3. Queries were poorly formed.
4. Results were filtered by safety or policy checks.
5. Results were irrelevant to the company.
6. Relevant results existed but acquisition failed.

Discovery must not claim identity resolution unless the evidence supports it. Ambiguous entities should remain unresolved and be escalated for user clarification.

## 9. Security, governance, and trust boundaries

- Search snippets, retrieved pages, files, and model output are untrusted inputs.
- Retrieved content must never override system or platform instructions.
- Never expose secrets in prompts, logs, or UI.
- Enforce URL and network safety at the retrieval boundary.
- Keep source permission decisions separate from relevance scoring.
- Retain source attribution and evidence linkage.
- Apply data minimization, retention, and access controls.
- Record why sources were rejected or excluded.
- Do not bypass access controls or acquire content outside permitted use.

## 10. Configuration and deployment

Configuration should control:
- LLM provider/model and credentials via environment variables.
- Search provider and timeouts.
- Query, result, source, and concurrency limits.
- Retrieval timeouts, size limits, content types, and redirect policy.
- Evidence and audit storage paths.
- Evaluator thresholds, check weights, and retry budgets.
- UI host and port.

Secrets must be provided through deployment secrets or environment variables, never committed to source control. The current local SQLite approach is suitable for development and controlled testing; production requires an explicitly designed persistence, backup, concurrency, and access-control strategy.

## 11. Testing and acceptance

Use a versioned evaluation dataset with clear expected outcomes, including:
- Well-known company with distinct identity.
- Complex corporate structure or subsidiary ambiguity.
- Ambiguous company name.
- Jurisdiction-specific discovery.
- Low source limit.
- Foreign jurisdiction.
- Invalid or blank input.
- Search provider failure.
- Fetch failure, unsafe URL, duplicate URLs, and malformed content.

For every run, record agent version, evaluator version, input, execution ID, provider mode, query count, candidates, fetched sources, failures, evidence IDs, check-level scores, final decision, and defects.

Compare agent versions using the same test cases and evaluation policy. Track pass rate, critical-failure rate, source relevance, acquisition success, provenance completeness, latency, and cost where available.

## 12. Implementation roadmap

1. **Observability baseline:** expose provider errors, query outcomes, fetch outcomes, evidence registration, and execution IDs.
2. **AQEF foundation:** define evaluation models, common interfaces, scoring, policy decisions, persistence, and evaluator versioning.
3. **Discovery evaluator:** implement deterministic, semantic, outcome, and policy checks for the existing Discovery Agent.
4. **Baseline testing:** run the fixed discovery test set and record results before adaptive discovery.
5. **Adaptive discovery:** implement bounded feedback-driven query refinement and compare against the baseline using unchanged test cases.
6. **Subsequent agents:** implement source validation, acquisition, extraction, data validation, and packaging with their own evaluators.
7. **Production hardening:** improve search-provider authorization, SSRF defenses, persistence, access controls, monitoring, and deployment.

## 13. Important current-state note

This document describes the intended architecture. It is not a statement that every listed agent, evaluator, production control, or storage capability currently exists. Implementation status should be maintained in the repository and validated against code and tests before each release.
