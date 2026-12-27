# Data Research Assistant — Agent End-to-End and Evaluation Flows

**Status:** Target workflow specification  
**Repository:** `puneet1983/research-assistant`  
**Target branch:** `main`

This document specifies the execution flow and the separate internal evaluation flow for each agent. The evaluator is an independent quality gate. It does not simply repeat the agent's own completion message.

## 1. Shared execution pattern

Every agent follows this contract:

1. Receive a validated input contract and execution context.
2. Check prerequisites and reject malformed input.
3. Perform its bounded task.
4. Emit structured output, trace metadata, warnings, and evidence references.
5. Send the output and trace to its independent evaluator.
6. Receive a decision: pass, conditional pass, retryable fail, or critical fail.
7. The orchestrator accepts, restricts, retries, or stops the hand-off.
8. Persist the execution and evaluation record.

### 1.1 Common agent output envelope

```json
{
  "agent_name": "example_agent",
  "execution_id": "EXEC-001",
  "status": "completed",
  "input_reference": "INPUT-001",
  "output": {},
  "metrics": {},
  "warnings": [],
  "errors": [],
  "evidence_references": [],
  "started_at": "ISO-8601",
  "completed_at": "ISO-8601",
  "agent_version": "version"
}
```

### 1.2 Common evaluator decision

```json
{
  "agent_name": "example_agent",
  "execution_id": "EXEC-001",
  "evaluator_version": "version",
  "status": "passed",
  "score": 91,
  "threshold": 85,
  "checks": [],
  "critical_findings": [],
  "remediation": [],
  "retryable": false
}
```

The envelope is illustrative. Concrete schemas should be enforced with typed models and versioned as implementation proceeds.

## 2. Discovery Agent

### 2.1 Purpose and input

Find candidate public sources relevant to a requested company and jurisdiction. It does not certify company identity or source authority merely because a search result was returned.

Input:
- Company name.
- Jurisdiction.
- Optional company identifiers and known aliases.
- Discovery objective or data scope.
- Maximum sources and bounded search settings.
- Execution ID and policy context.

### 2.2 End-to-end execution flow

```mermaid
flowchart TD
    A[Receive company and jurisdiction] --> B[Validate and normalize input]
    B --> C[Create discovery context]
    C --> D[LLM query planner]
    D --> E{Planner output valid?}
    E -->|No| F[Configured deterministic fallback]
    E -->|Yes| G[Validate and bound queries]
    F --> G
    G --> H[Execute search provider calls]
    H --> I[Normalize and deduplicate results]
    I --> J[Classify candidate source types]
    J --> K[Apply URL and policy prechecks]
    K --> L[Build discovery result and trace]
    L --> M[Independent Discovery Evaluator]
    M --> N{Evaluation decision}
    N -->|Pass| O[Send candidates downstream]
    N -->|Conditional| P[Send candidates with warnings]
    N -->|Retryable fail| Q[Remediation / bounded rerun]
    N -->|Critical fail or exhausted| R[Stop and return partial result]
    Q --> D
```

### 2.3 Separate internal evaluation flow

```mermaid
flowchart TD
    A[Discovery output + trace] --> B[Contract checks]
    B --> C[Input and jurisdiction checks]
    C --> D[Search execution diagnostics]
    D --> E[Query relevance and coverage]
    E --> F[Candidate relevance and deduplication]
    F --> G[Identity evidence and ambiguity]
    G --> H[Source classification and authority signals]
    H --> I[Policy and URL checks]
    I --> J[Evidence / provenance reference checks]
    J --> K[Score and severity aggregation]
    K --> L{Decision}
    L -->|Pass| M[Accept]
    L -->|Conditional| N[Accept with restrictions]
    L -->|Retryable| O[Return actionable feedback]
    L -->|Critical| P[Reject / human clarification]
```

### 2.4 Evaluation checks

| Check | Expected behavior | Failure handling |
|---|---|---|
| Input contract | Company and jurisdiction are valid | Reject before search |
| Query plan | Queries reflect company, jurisdiction, and objective | Retry planning if recoverable |
| Provider execution | Every query has explicit success/error state | Provider failure is not reported as empty results |
| Coverage | Candidate count and source mix are assessed against objective | Conditional or retry |
| Relevance | Candidate sources plausibly relate to target company | Filter or retry |
| Identity ambiguity | Conflicting entity candidates are surfaced | Human clarification; do not guess |
| URL safety | URLs pass safety validation | Reject unsafe candidates |
| Limits | Query, result, and source caps are obeyed | Critical control failure |
| Traceability | Query and candidate origins are recorded | Fail if required trace is missing |

### 2.5 Remediation examples

- Provider error: retry provider within a bounded retry policy; do not ask the LLM to invent results.
- No results with successful provider response: revise query strategy if the query plan is weak.
- Ambiguous company identity: request a ticker, registration number, country, or other disambiguating input.
- Candidate relevance failure: exclude irrelevant candidates and record the reason.
- Source cap exceeded: deterministically enforce the configured cap.

## 3. Source Validation Agent

### 3.1 End-to-end execution flow

```mermaid
flowchart TD
    A[Receive discovery candidates] --> B[Validate candidate contract]
    B --> C[Normalize domain and source metadata]
    C --> D[Assess publisher identity and source type]
    D --> E[Assess company relevance]
    E --> F[Assess authority and corroboration signals]
    F --> G[Assess accessibility and permitted-use constraints]
    G --> H[Assign source decision and rationale]
    H --> I[Independent Source Validation Evaluator]
    I --> J{Decision}
    J -->|Pass| K[Approved source set]
    J -->|Conditional| L[Approved with restrictions]
    J -->|Retryable| M[Reassess / obtain missing metadata]
    J -->|Critical| N[Reject source or stop]
```

### 3.2 Separate evaluation flow

1. Validate that each candidate has a URL and origin trace.
2. Check publisher/domain identity signals; domain suffix alone is not proof of authority.
3. Assess relevance to the requested entity and jurisdiction.
4. Check whether authority classification is supported by evidence.
5. Check access and permitted-use status.
6. Verify that accepted/rejected decisions have explicit reasons.
7. Check that no prohibited source is passed to acquisition.
8. Score and issue an independent decision.

### 3.3 Evaluation dimensions

- Candidate coverage and decision completeness.
- Company and jurisdiction relevance.
- Publisher identity confidence.
- Authority classification quality.
- Corroboration and source diversity.
- Accessibility and policy compliance.
- Decision rationale and traceability.

A source may be relevant but not authoritative. Keep relevance, authority, and permission as separate attributes.

## 4. Acquisition Agent

### 4.1 End-to-end execution flow

```mermaid
flowchart TD
    A[Receive approved sources] --> B[Validate acquisition permissions and limits]
    B --> C[Schedule bounded fetches]
    C --> D[Safe URL and network validation]
    D --> E[Fetch content]
    E --> F[Validate response and content type]
    F --> G[Normalize and hash content]
    G --> H[Register evidence and provenance]
    H --> I[Build acquisition manifest]
    I --> J[Independent Acquisition Evaluator]
    J --> K{Decision}
    K -->|Pass| L[Documents available for extraction]
    K -->|Conditional| M[Partial manifest with gaps]
    K -->|Retryable| N[Retry eligible failures]
    K -->|Critical| O[Stop unsafe or non-compliant acquisition]
```

### 4.2 Separate evaluation flow

- Verify only approved source references were fetched.
- Verify fetch outcomes are recorded for every attempt.
- Verify content type, size, timeout, and redirect rules.
- Verify content is non-empty and usable where success is claimed.
- Verify content hashes and evidence IDs.
- Verify source URL, acquisition timestamp, execution ID, and provenance.
- Verify failed fetches are distinguished from empty valid pages.
- Verify no unsafe or unauthorized acquisition occurred.

### 4.3 Evaluation dimensions

Fetch completion, usable-content rate, integrity, provenance completeness, policy compliance, and failure transparency.

A fetch returning HTTP success is not necessarily a successful acquisition. The content must also be usable and registered correctly.

## 5. Extraction Agent

### 5.1 End-to-end execution flow

```mermaid
flowchart TD
    A[Receive acquired documents and target schema] --> B[Validate evidence references]
    B --> C[Select extraction strategy]
    C --> D[Extract candidate fields]
    D --> E[Normalize types and units]
    E --> F[Attach supporting evidence spans]
    F --> G[Emit structured extraction result]
    G --> H[Independent Extraction Evaluator]
    H --> I{Decision}
    I -->|Pass| J[Send extracted fields to validation]
    I -->|Conditional| K[Send fields with uncertainty flags]
    I -->|Retryable| L[Retry selected fields / documents]
    I -->|Critical| M[Reject unsupported claims]
```

### 5.2 Separate evaluation flow

- Validate output against the requested schema.
- Check required fields and types.
- Verify each extracted value links to an acquired evidence item.
- Check that evidence spans actually support the extracted value.
- Detect unsupported inference, hallucinated values, and unit/date errors.
- Check duplicate or conflicting extraction results.
- Measure confidence and preserve unknown values as unknown.

### 5.3 Evaluation dimensions

Schema validity, field completeness, evidence support, extraction accuracy, normalization correctness, and uncertainty handling.

The evaluator must not treat a plausible-looking value as correct unless supporting evidence exists.

## 6. Data Validation Agent

### 6.1 End-to-end execution flow

```mermaid
flowchart TD
    A[Receive extracted fields and evidence] --> B[Validate schema and lineage]
    B --> C[Run field-level rules]
    C --> D[Check formats, ranges, and units]
    D --> E[Compare values across sources]
    E --> F[Identify conflicts and missing values]
    F --> G[Assign validation states]
    G --> H[Independent Data Validation Evaluator]
    H --> I{Decision}
    I -->|Pass| J[Validated data]
    I -->|Conditional| K[Flagged data with limitations]
    I -->|Retryable| L[Request targeted re-extraction]
    I -->|Critical| M[Reject invalid or unsupported data]
```

### 6.2 Separate evaluation flow

- Verify every value retains lineage to source evidence.
- Check configured data type, range, format, and domain rules.
- Verify cross-source comparisons are meaningful and period-aligned.
- Confirm contradictions are surfaced rather than silently overwritten.
- Check missing values and failed validations are explicit.
- Verify accepted values meet the defined evidence threshold.

### 6.3 Evaluation dimensions

Rule coverage, consistency, conflict handling, lineage, completeness, and correct use of unresolved/invalid states.

## 7. Packaging / Report Agent

### 7.1 End-to-end execution flow

```mermaid
flowchart TD
    A[Receive validated results and evaluation records] --> B[Assemble company and source summary]
    B --> C[Attach evidence index and provenance]
    C --> D[Include unresolved fields and limitations]
    D --> E[Build final structured package]
    E --> F[Independent Packaging Evaluator]
    F --> G{Decision}
    G -->|Pass| H[Publish result in workspace]
    G -->|Conditional| I[Publish with clear warnings]
    G -->|Retryable| J[Repair package]
    G -->|Critical| K[Withhold package and report issue]
```

### 7.2 Separate evaluation flow

- Check required package sections and schema.
- Verify every material claim has evidence linkage.
- Verify source URLs and attribution are retained.
- Check evaluation results and limitations are represented accurately.
- Ensure unresolved identity or data conflicts are not presented as facts.
- Check no unsupported claims or fabricated citations exist.
- Verify package execution ID and version metadata.

### 7.3 Evaluation dimensions

Completeness, factual grounding, provenance coverage, clarity of uncertainty, schema compliance, and consistency with upstream evaluator decisions.

## 8. Orchestrator-level evaluation and control

Agent evaluators assess individual agent outcomes. The orchestrator also needs workflow-level checks:

- Were agents called in the correct order?
- Were only accepted outputs passed downstream?
- Were retry budgets and timeouts enforced?
- Were critical failures propagated?
- Were execution IDs and evidence references preserved across hand-offs?
- Did the final package reflect partial failures and warnings?
- Was the workflow stopped when required user clarification was missing?

The orchestrator must not override a critical evaluator failure simply because later agents could produce an output.

## 9. Retry and remediation policy

Retries should be targeted, bounded, and based on evaluator feedback.

| Failure type | Example | Appropriate response |
|---|---|---|
| Transient technical | Search timeout | Retry within configured budget |
| Planner quality | Queries omit jurisdiction | Replan with explicit feedback |
| Insufficient coverage | Too few relevant sources | Adaptive discovery if permitted |
| Identity ambiguity | Multiple plausible companies | Ask user to disambiguate |
| Policy violation | Unsafe URL or disallowed access | Reject; do not retry around the restriction |
| Evidence integrity | Missing hash or provenance | Reacquire or fail the evidence record |
| Extraction quality | Unsupported field value | Re-extract from cited evidence |
| Validation conflict | Two sources disagree | Preserve conflict; seek corroboration |
| Packaging defect | Missing evidence index | Repair package and reevaluate |

Every retry creates a traceable attempt linked to the parent execution. Do not erase earlier failures.

## 10. Evaluation score design

Initial score weights should be agent-specific. Example Discovery Agent weights:

| Dimension | Weight |
|---|---:|
| Input validation | 5 |
| Search execution | 10 |
| Discovery coverage | 15 |
| Source relevance | 15 |
| Source authority signals | 15 |
| Identity resolution | 15 |
| Acquisition outcome | 10 |
| Evidence and provenance | 10 |
| Policy compliance | 5 |
| **Total** | **100** |

Initial thresholds: 85+ pass, 70–84 conditional pass, below 70 fail. Critical policy, identity-integrity, or provenance failures override the numerical score. Thresholds must be calibrated using labeled test cases.

Do not reuse Discovery Agent weights for all other agents. Define and version a check catalog and weights per agent.

## 11. Test and measurement strategy

For each agent:
1. Define input fixtures and expected outcomes.
2. Include normal, edge, ambiguous, negative, and provider-failure cases.
3. Run deterministic checks as unit tests.
4. Run semantic evaluation against a labeled reference set.
5. Record evaluator version and model version.
6. Compare results across agent versions using identical cases.
7. Track false-pass and false-fail rates, not just average score.

For Discovery Agent, include Infosys, Tata Motors, an ambiguous company name, HDFC Bank, Wipro with a low source limit, Microsoft in a foreign jurisdiction, blank input, search-provider failure, duplicate URLs, and unsafe URL cases.

## 12. Operational evaluation record

Persist at least:
- Execution ID, agent name, agent version, evaluator version.
- Input and output references.
- Check ID, result, severity, score, rationale.
- Critical findings and remediation.
- Retry attempt and parent execution.
- Final decision and timestamp.

This supports audit, regression testing, quality dashboards, and before/after comparison.

## 13. Implementation sequence

1. Add observability to the current Discovery Agent so provider errors and actual search outcomes are visible.
2. Implement common AQEF models, interfaces, scoring, and persistence.
3. Add the Discovery Agent evaluator and run the baseline test suite.
4. Fix defects revealed by baseline evaluation.
5. Implement adaptive discovery and compare with the same baseline cases.
6. Add evaluators alongside each subsequent agent, not after the entire pipeline is built.
7. Add workflow-level evaluation and operational dashboards.

## 14. Current-state caveat

This is a target flow specification. The existing repository currently contains a partial discovery implementation; the other agents and their evaluators may be planned rather than implemented. Treat diagrams and contracts as design targets until corresponding code and tests are present.
