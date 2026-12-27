# AQEF Implementation Notes

## Current implementation slice

The first AQEF implementation is integrated into the Discovery Agent.

### Implemented
- Shared evaluation result/check model in `server/evaluation/models.py`.
- Shared score and decision policy in `server/evaluation/base.py`.
- SQLite evaluation persistence in `server/evaluation/store.py`.
- Deterministic Discovery Agent evaluator in `server/evaluation/discovery_evaluator.py`.
- LangGraph evaluation node after discovery packaging.
- Per-query search diagnostics in Discovery Agent output.
- UI summary displays evaluation status and score.
- Configurable pass and conditional thresholds in `config.yaml`.
- Initial unit tests in `tests/test_aqef.py`.

### Evaluation behavior
The first version uses deterministic checks only. It checks:
- Company input is present.
- At least one search provider query returned successfully.
- Candidate sources were discovered.
- Candidate source IDs, URLs, classifications, and rationales are present.
- Discovery explicitly defers identity verification.
- Every candidate has a recorded acquisition outcome.
- Fetched documents include evidence ID, URL, and retrieval timestamp.
- Candidate count does not exceed the configured source limit.
- Search diagnostics include an outcome for every planned query.

The evaluator persists each result in the configured evaluation database. The output is attached as `evaluation` to the Discovery Agent result.

### Important limitations
- Semantic relevance of a source to the company is not yet independently evaluated.
- Domain classification is heuristic and is not proof of source authority.
- Legal entity identity is not resolved by this Discovery Agent stage.
- No automatic remediation/retry loop is enabled yet. The evaluator reports retryability and remediation suggestions for the orchestrator or a later implementation.
- Score weights and thresholds are initial defaults and must be calibrated against labeled test cases.
- A passing deterministic score means structural checks passed; it does not mean that all discovered information is factually verified.

## Configuration

```yaml
evaluation:
  database_path: ./data/evaluation.db
  pass_threshold: 85
  conditional_threshold: 70
```

Override the database path with `EVALUATION_DB_PATH`. Existing environment-specific configuration should keep the database outside ephemeral container storage when persistence is required.

## Run tests

From the repository root:

```bash
python -m pip install -r requirements.txt
pytest -q tests/test_aqef.py
pytest -q
```

## Expected output fields

Discovery output now includes:
- `search_diagnostics.attempted_query_count`
- `search_diagnostics.successful_query_count`
- `search_diagnostics.failed_query_count`
- `search_diagnostics.query_results[]`
- `evaluation.status`
- `evaluation.score`
- `evaluation.checks[]`
- `evaluation.remediation[]`
- `evaluation.evaluation_id`

## Next AQEF increments

1. Execute the baseline discovery workbook cases and record actual outputs.
2. Add semantic relevance checks grounded in source content and labeled examples.
3. Add evaluator calibration and false-pass/false-fail measurement.
4. Add orchestrator-enforced retry and conditional hand-off behavior.
5. Add agent-specific evaluator implementations as subsequent agents are introduced.
