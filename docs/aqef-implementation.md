# AQEF Stage-Level Evaluation

## Design

AQEF now distinguishes three dimensions:
- **Execution lifecycle:** whether a stage ran, failed, was skipped or used a fallback.
- **Stage quality:** whether the stage output met its stage-specific deterministic expectations.
- **Agent quality:** whether the complete agent output met the agent-level acceptance checks.

A successful agent execution does not imply successful quality evaluation. A planner fallback is recorded separately from the agent execution result.

## Discovery Agent stages

The initial stage trace covers:
1. Planning — query count, planner mode and fallback event.
2. Search — attempted/successful/failed query counts and candidate count.
3. Acquisition — candidate, fetched and failed counts.
4. Packaging — candidate and document counts.

Each stage record includes timestamps, duration, execution status, metrics, fallback flag and error text. AQEF attaches a separate `quality_evaluation` to every stage.

## Agent-level checks

Checks that depend on candidate or document existence are now `not_applicable` when their prerequisite data does not exist. Not-applicable checks are excluded from the score denominator. The upstream discovery-coverage check remains failed when no candidate is found.

## Metadata contract

Planner metadata distinguishes configured and actual provider/model. If LLM planning falls back, the output identifies the deterministic planner as the actual provider and records the LLM failure as the fallback reason.

## Current limitations

- Stage quality rules are deterministic and intentionally small; semantic relevance is deferred.
- Stage trace is currently persisted inside the agent evaluation JSON, not in a separate normalized stage table.
- Search transport success and parsed-result success are separate metrics; the latter is represented by candidate count.
- This increment does not implement automatic retries or orchestration decisions.

## Tests

Run:

```bash
pytest -q tests/test_aqef.py
pytest -q
```
