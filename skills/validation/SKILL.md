---
name: research-validation
description: Validate research findings and summaries for completeness, factual fidelity, numerical integrity, context preservation, balance, and evidence traceability.
---

# Validation Skill

## Objective
Independently review synthesized findings against the extracted evidence before report generation.

## Checks
1. **Completeness:** Are all research questions addressed or explicitly marked unanswered? Are material findings, exceptions, and limitations retained?
2. **Factual fidelity:** Does each material claim follow from its cited evidence? Has certainty or meaning been overstated?
3. **Numerical integrity:** Do values, signs, units, currencies, scales, dates, periods, denominators, and comparison bases match the source?
4. **Context preservation:** Are scope, geography, population, sample, methodology, qualifications, and caveats retained?
5. **Traceability:** Does every material finding reference existing evidence IDs, and does each evidence ID resolve to a source?
6. **Balance:** Are relevant contradictions and counter-evidence represented?
7. **Inference discipline:** Are calculations, interpretations, and causal claims clearly labelled and justified?
8. **Format compliance:** Does the output meet the user's requested structure and audience level?

## Hard-failure conditions
Reject or return for correction if:
- a material claim has no supporting evidence;
- a material number or period is altered;
- evidence IDs or source references do not resolve;
- a material qualification has been removed and this changes the meaning;
- contradictory evidence is concealed;
- the report presents an inaccessible source as verified.

Do not allow a high aggregate score to override a hard failure.

## Output contract
Return:
- `validation_status`: `passed`, `passed_with_warnings`, or `failed`;
- checks with `pass`, `warning`, or `fail`;
- issues with affected finding/evidence IDs;
- required corrections;
- unresolved limitations.

Only findings that pass critical checks should proceed as validated findings. Warnings must be disclosed.
