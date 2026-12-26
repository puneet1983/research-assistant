import pytest

from server.skill_registry import list_skills, load_skill


def test_list_skills_returns_six_skills():
    result = list_skills()
    assert result["count"] == 6
    names = {item["name"] for item in result["skills"]}
    assert names == {
        "research-orchestrator",
        "discovery",
        "fetch-extraction",
        "summarization",
        "validation",
        "report-generation",
    }


@pytest.mark.parametrize(
    "name",
    [
        "research-orchestrator",
        "discovery",
        "fetch-extraction",
        "summarization",
        "validation",
        "report-generation",
    ],
)
def test_load_skill_returns_markdown(name):
    result = load_skill(name)
    assert result["name"] == name
    assert result["content_type"] == "text/markdown"
    assert result["instructions"].startswith("---")
    assert len(result["instructions"]) > 100


def test_load_skill_rejects_unknown_or_traversal_names():
    with pytest.raises(ValueError, match="Unknown skill"):
        load_skill("../secrets")
    with pytest.raises(ValueError, match="Unknown skill"):
        load_skill("not-a-real-skill")