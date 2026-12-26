---
name: research-report-generation
description: Create a structured research report from validated findings, evidence records, and source metadata.
---

# Report Generation Skill

## Objective
Produce a clear, audience-appropriate report without introducing claims beyond the validated research package.

## Inputs
- research brief;
- validated findings and validation status;
- evidence records;
- source metadata;
- unresolved issues and limitations;
- user's requested format and audience.

## Method
1. Use validated findings only. Do not silently repair or reinterpret failed findings; request revalidation.
2. Organize findings around the research questions and decision needs.
3. Place source citations or links next to the claims they support.
4. Preserve relevant values, units, periods, comparisons, qualifications, and uncertainty.
5. Distinguish evidence, interpretation, and recommendations.
6. Include conflicting evidence and limitations.
7. Do not invent source details, publication dates, citations, or conclusions.
8. Follow the user's requested format. If unspecified, produce Markdown.

## Default report structure
1. Title
2. Executive summary
3. Research objective and questions
4. Scope and methodology
5. Key findings
6. Evidence and source analysis
7. Conflicting evidence and alternative interpretations
8. Limitations and information gaps
9. Conclusions
10. Sources

## Finding presentation pattern
**Finding:** Evidence-supported conclusion.  
**Evidence:** Source title, URL, and evidence reference.  
**Context:** Period, scope, qualification, and comparison basis.  
**Confidence:** High / medium / low / insufficient evidence.

## Output contract
Return the complete report and a short note identifying any validation warnings or unresolved evidence gaps.
