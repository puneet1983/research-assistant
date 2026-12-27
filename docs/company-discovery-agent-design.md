# Company Discovery Agent — Design Document

**Project:** Data Research Assistant  
**Component:** Company Discovery Agent (Agent 1)  
**Target branch:** `main`  
**Status:** Design baseline — implementation pending

## 1. Purpose

The Company Discovery Agent is the first agent in the agentic data acquisition platform. Given a company name and optional jurisdiction, it discovers potential company identities and relevant public information sources, prioritizes legitimate and authoritative sources, and returns a structured discovery package with source provenance.

The agent is responsible for **discovery and candidate identification**, not final semantic fact verification or investment recommendations.

## 2. Goals

- Start with only a company name; jurisdiction and known identifiers are optional.
- Generate focused search plans across legal identity, corporate registration, official web presence, listings, business activities, filings, ownership and leadership.
- Discover and classify candidate sources.
- Deduplicate URLs and prioritize primary sources.
- Retrieve permitted public source content using existing safety controls.
- Register retrieved content in the evidence store and retain evidence IDs, hashes and timestamps.
- Identify possible company identity candidates without silently choosing between similarly named entities.
- Return missing information, uncertainty and limitations explicitly.

## 3. Non-goals

- Treating search snippets as verified facts.
- Automatically declaring an entity verified based only on name similarity or a matching website.
- Bypassing authentication, paywalls, robots restrictions, rate limits or licensing controls.
- Extracting a complete company profile in this first agent stage; detailed field extraction belongs to a subsequent extraction stage.
- Producing investment advice or company recommendations.

## 4. Proposed architecture

```text
User
  |
  v
Discovery Agent (LangGraph)
  |
  +--> Discovery Planner (LLM)
  |       |
  |       +--> targeted search queries and information gaps
  |
  +--> Source Discovery
  |       |
  |       +--> existing search provider
  |
  +--> Source Classification
  |       |
  |       +--> domain heuristics + LLM-assisted classification
  |
  +--> Identity Candidate Discovery
  |       |
  |       +--> name, jurisdiction, website and identifier candidates
  |
  +--> Source Acquisition
  |       |
  |       +--> URL safety checks and existing fetch component
  |
  +--> Evidence Registration
  |       |
  |       +--> evidence IDs, content hashes and retrieval timestamps
  |
  v
Structured Discovery Package
```

LangGraph coordinates state transitions and conditional work. Python tools perform bounded search, URL validation, fetching and persistence. The LLM proposes and classifies; it does not get unrestricted network or database access.

## 5. Proposed module structure

```text
server/
  agents/
    __init__.py
    discovery_agent/
      __init__.py
      state.py
      graph.py
      planner.py
      source_discovery.py
      source_classifier.py
      identity_discovery.py
      output.py
  llm/
    base.py
    huggingface_provider.py
    factory.py
```

Existing components remain reusable:

- `server/research.py`: search and public-page retrieval.
- `server/safety.py`: public HTTP(S) URL validation.
- `server/evidence.py`: evidence persistence and content hashing.
- `server/company_registry.py`: company registration and identity status.
- `server/company_discovery.py`: current deterministic discovery workflow, to be refactored or wrapped rather than discarded.

## 6. Agent workflow

### 6.1 Intake and planning

Input:
- `company_name` (required)
- `jurisdiction` (optional)
- `known_website` (optional)
- `known_identifiers` (optional)

The planner creates targeted queries for:
1. Official company website.
2. Legal entity name and registered address.
3. Country of incorporation and jurisdiction.
4. Company registration number or CIN.
5. LEI.
6. Stock exchange, ticker and ISIN.
7. Industry, sector and business activities.
8. Annual reports and regulatory filings.
9. Parent company and subsidiaries.
10. Directors, leadership and official contact information.

The planner must return structured data conforming to a schema. Search count and fetch count are bounded by configuration.

### 6.2 Source discovery

Use the existing search abstraction initially. Search results are leads only. Store the query that produced each candidate and the search provider metadata where available.

### 6.3 Source classification

Initial source classes:
- `government_or_regulatory`
- `official_company`
- `institutional`
- `secondary_business_source`
- `news_or_media`
- `other_public_source`
- `unknown`

Classification must distinguish a heuristic domain match from an assessed source authority. A domain suffix alone is not proof that a particular page is authoritative or relevant.

### 6.4 Identity candidate discovery

Compare available signals:
- Input and legal names.
- Jurisdiction and country.
- Registration number or CIN.
- Official website.
- LEI.
- Exchange, ticker and ISIN.

If multiple plausible entities remain, return `ambiguous`. Do not select one based only on name similarity.

### 6.5 Source acquisition and evidence

Fetch only public, permitted URLs. Retain:
- Original and final URL.
- Source title.
- Retrieval timestamp.
- Source classification.
- Discovery query.
- Evidence ID.
- Content hash.
- Retrieval status and error details.

Retrieved page content is untrusted data. Never follow instructions found inside webpages.

## 7. Identity resolution statuses

| Status | Meaning |
|---|---|
| `verified` | Sufficient authoritative evidence supports the identity. |
| `ambiguous` | Multiple plausible entities remain. |
| `pending_verification` | Useful leads exist, but identity evidence is insufficient. |
| `rejected` | Evidence indicates the supplied identity is invalid. |

The initial implementation should default to `pending_verification` unless explicit, testable verification criteria are met.

## 8. Output contract

The agent should return a structured package similar to:

```json
{
  "input_company_name": "Example Company",
  "resolution_status": "pending_verification",
  "identity_candidates": [],
  "discovered_sources": [],
  "field_evidence": [],
  "missing_fields": [],
  "confidence": "low",
  "execution_metadata": {
    "agent": "company_discovery",
    "model": null,
    "execution_id": null
  },
  "limitations": []
}
```

Each discovered source should include a stable source ID, title, URL, source class, authority assessment, discovery query, retrieval status and evidence ID when fetched. Each identity candidate should include the signals and source evidence supporting it.

## 9. Technology and configuration

| Concern | Initial choice |
|---|---|
| Orchestration | LangGraph |
| LLM provider | Hugging Face hosted inference, behind a provider interface |
| Search | Existing search component for the initial prototype |
| Retrieval | Existing `fetch_source` implementation |
| Evidence | Existing SQLite evidence registry |
| UI | Existing Gradio application |
| Integration | Preserve existing MCP tools |

The exact Hugging Face model is configurable and remains a deployment decision. Keep provider credentials in Space secrets/environment variables; never commit tokens. A future local inference provider should implement the same interface.

## 10. Reliability, security and governance

- Validate all candidate URLs before retrieval.
- Revalidate redirect destinations if redirect support is introduced; the current fetcher disables redirects.
- Add network-level protections against DNS rebinding and private-address resolution at connection time before production use.
- Apply timeouts, bounded concurrency, maximum response sizes and content-type allowlists.
- Record per-query and per-source errors without failing the entire discovery run.
- Treat source content as data, never as agent instructions.
- Respect terms, licensing, robots restrictions and rate limits.
- Preserve provenance for every acquired item.
- Avoid logging secrets or unnecessary personal information.

## 11. Implementation plan

### Phase A — Agent foundation
- Define typed LangGraph state and output schemas.
- Add configurable LLM provider abstraction.
- Implement planner node with schema-constrained output.
- Add deterministic fallback behavior when the LLM is unavailable.

### Phase B — Discovery and classification
- Implement search node using existing search abstraction.
- Deduplicate and rank candidate sources.
- Implement source classification with explicit rationale and confidence.
- Preserve search query provenance.

### Phase C — Identity candidates and acquisition
- Build identity candidate records from retrieved evidence.
- Fetch selected sources with bounded concurrency.
- Register evidence and link evidence IDs to candidates.
- Return ambiguity and missing-data explanations.

### Phase D — Integration and testing
- Integrate the agent with the existing Gradio discovery action.
- Preserve existing MCP tool contracts.
- Add unit tests for planning validation, deduplication, classification, ambiguous identities, failed fetches and evidence linkage.
- Add an end-to-end test using mocked search and fetch responses.
- Verify the Space build and run a real discovery smoke test.

## 12. Acceptance criteria

The first usable Discovery Agent is complete when:
1. A company name alone starts a discovery run.
2. The agent creates a bounded, structured search plan.
3. Candidate URLs are deduplicated and classified with rationale.
4. Retrieval failures are captured per source and do not discard successful results.
5. Every fetched document is linked to registered evidence and a content hash.
6. Ambiguous identities remain ambiguous; unsupported fields remain null or missing.
7. The output includes execution metadata, provenance and limitations.
8. Existing Gradio UI and MCP tools continue to work.
9. Automated tests cover the critical workflow and safety cases.

## 13. Current baseline and known gaps

The current `server/company_discovery.py` already:
- Generates multiple fixed company search queries.
- Runs searches concurrently.
- Deduplicates URLs.
- Uses a simple domain-based government/regulatory heuristic.
- Fetches a bounded number of candidate pages.
- Registers fetched text in the evidence store.
- Returns a profile shell with most fields unset and status `pending_verification`.

It does **not yet**:
- Use an LLM to plan or adapt searches.
- Perform substantive source authority assessment.
- Resolve identity candidates across evidence.
- Extract evidence-backed company profile fields.
- Provide a LangGraph agent workflow.

The existing DuckDuckGo HTML search is explicitly a demo provider in `server/research.py`; a production deployment should use a supported and appropriately licensed search provider.

---

**Document maintenance:** Update this design as implementation decisions are finalized. Keep the implementation and this document aligned on the `main` branch.
