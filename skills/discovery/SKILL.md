---
name: research-discovery
description: Find and prioritize candidate sources for a research task, recording source metadata and relevance.
---

# Discovery Skill

## Objective
Identify credible candidate sources that can answer the user's research questions.

## Method
1. Parse the research questions and scope supplied by the orchestrator.
2. Search using focused queries that cover each research question.
3. Prefer primary sources: government departments, regulators, company filings, original datasets, standards bodies, and original research.
4. Use reputable institutions and specialist publications for context and corroboration.
5. Treat search snippets as discovery leads, not verified evidence.
6. Identify duplicates, outdated sources, promotional material, and sources outside the requested time period.
7. Do not bypass authentication, paywalls, rate limits, robots restrictions, or other access controls.

## Output contract
Return candidate records:
- `source_id`
- `title`
- `url`
- `publisher`
- `publication_date` (or `not_stated`)
- `source_type`
- `discovery_snippet`
- `relevance_to_question`
- `priority` (`high`, `medium`, `low`)
- `retrieval_status` (`not_fetched`)

Assign stable source IDs and preserve them through subsequent stages.
