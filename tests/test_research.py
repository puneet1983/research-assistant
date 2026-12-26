from server.research import create_research_report, summarize_findings


def test_report_contains_topic_and_source():
    findings = [{
        "claim": "Example claim",
        "evidence": "A short evidence summary.",
        "source_url": "https://example.org/report",
        "published_date": "2025-01-01",
    }]
    result = create_research_report("Example topic", findings)
    assert result["format"] == "markdown"
    assert "# Research Report: Example topic" in result["report"]
    assert "https://example.org/report" in result["report"]


def test_summarize_preserves_evidence():
    result = summarize_findings("Example", [{"claim": "A", "evidence": "B"}])
    assert result["finding_count"] == 1
    assert result["findings"][0]["claim"] == "A"
