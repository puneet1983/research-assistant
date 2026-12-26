---
name: research-fetch-extraction
description: Retrieve accessible, authorized sources and extract traceable evidence relevant to research questions.
---

# Fetch & Extraction Skill

## Objective
Retrieve selected sources and turn relevant content into traceable evidence records.

## Method
1. Fetch only public sources or sources the user is authorized to access.
2. Do not bypass authentication, paywalls, rate limits, robots restrictions, or technical controls.
3. Confirm the fetched page corresponds to the discovered title and URL.
4. Extract content relevant to the research questions; retain surrounding context needed to interpret it.
5. Capture short exact excerpts as quotations and record a page, section, heading, table, paragraph, or timestamp where available.
6. Distinguish direct statements from calculations and interpretation.
7. Preserve dates, units, currencies, denominators, reporting periods, comparison bases, qualifications, and caveats.
8. Mark inaccessible, missing, or ambiguous content explicitly. Never invent it.

## Evidence record
```json
{
  "evidence_id": "E001",
  "source_id": "S001",
  "claim_text": "Concise statement supported by this evidence",
  "verbatim_excerpt": "Short exact source excerpt",
  "location": "Section 2, paragraph 3",
  "metric": null,
  "value": null,
  "unit": null,
  "period": null,
  "comparison_period": null,
  "qualifications": [],
  "evidence_type": "source_statement",
  "extraction_status": "verified"
}
```

Use `null` when a field is not stated. Do not store a calculated value as a source-reported value.

## Output contract
Return:
- source metadata and retrieval status;
- extracted evidence records linked to `source_id`;
- extraction gaps, ambiguities, and relevant context.

Keep stable source and evidence IDs.
