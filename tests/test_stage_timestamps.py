from datetime import datetime, timezone

from server.agents.discovery_agent.graph import _stage


def test_stage_uses_wall_clock_timestamp_and_monotonic_duration():
    started_at = datetime.now(timezone.utc).isoformat()
    stage = _stage(
        "test",
        started=0.0,
        metrics={"checked": True},
        started_at=started_at,
    )

    parsed = datetime.fromisoformat(stage["started_at"])
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timezone.utc.utcoffset(parsed)
    assert stage["started_at"] == started_at
    assert stage["duration_ms"] >= 0
