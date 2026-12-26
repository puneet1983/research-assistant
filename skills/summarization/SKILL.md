---
name: research-summarization
description: Synthesize extracted research evidence into balanced, structured findings without losing material facts, numbers, context, or qualifications.
---

# Summarization Skill

## Objective
Create a concise but evidence-faithful synthesis from extracted evidence. Do not summarize from search snippets when extracted source evidence is available.

## Method
1. Group evidence by research question and theme.
2. Identify common findings, differences, contradictions, and evidence gaps.
3. For every material claim, retain supporting `evidence_id` values.
4. Preserve exact numerical values, units, currency and scale, periods, denominators, comparison baselines, and whether values are actuals, estimates, forecasts, or targets.
5. Retain qualifications, exceptions, population/geography, methodology, and uncertainty that change the meaning.
6. Distinguish source statements, calculations, interpretation, and inference.
7. Do not infer causation from correlation or generalize beyond the source's population and period.
8. Do not invent missing facts. Use `not_stated` or `insufficient_evidence`.
9. Represent contradictory evidence rather than silently resolving it. Explain plausible differences in definitions, dates, samples, or methods when supported.

## Finding record
```json
{
  "finding_id": "F001",
  "research_question": "RQ1",
  "finding_statement": "Evidence-supported synthesis",
  "supporting_evidence_ids": ["E001", "E004"],
  "contradicting_evidence_ids": ["E007"],
  "interpretation": "What the evidence may indicate",
  "limitations": ["Limitation supported by the evidence set"],
  "confidence": "medium"
}
```

Confidence values: `high`, `medium`, `low`, `insufficient_evidence`. Explain confidence briefly; do not treat it as a statistical probability.

## Quality self-review
Before handoff, check completeness, factual fidelity, numerical integrity, context preservation, traceability, and balance. Flag any failed check for the Validation Skill.

## Output contract
Return structured findings, a concise synthesis per research question, unresolved questions, conflicts, and limitations. Every material finding must link to evidence IDs.
