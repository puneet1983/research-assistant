# Discovery Agent Test Cases

These CSV files are Excel-compatible: open them directly in Microsoft Excel or import them as UTF-8 CSV files.

## Files
- `test_cases.csv`: fixed baseline and adaptive test inputs with expected behaviour.
- `execution_log.csv`: one row per execution; record the execution ID, provider/planner diagnostics, counts, evidence IDs, defects, and pass/fail result.
- `before_after_comparison.csv`: compare baseline and adaptive runs using identical test inputs.
- `evaluation_rubric.csv`: 0–3 scoring rubric for consistent manual assessment.

## Test procedure
1. Run each test case against the baseline agent before changing its behavior.
2. Record the run date, agent version, planner mode, provider errors, query count, candidate count, fetch count, and evidence IDs.
3. Repeat the same cases after adaptive discovery is implemented. Keep jurisdiction and source limits unchanged.
4. Compare measured outcomes; do not infer success from a completion message alone.
5. A zero-result run is not automatically a discovery failure: distinguish provider errors, successful empty search, irrelevant results, policy filtering, and acquisition failures.

## Current-stage expectations
The current discovery implementation may return `pending_verification` and low identity confidence. That is an explicit limitation of the current stage, not automatically a test failure. Do not claim identity verification without supporting evidence.
