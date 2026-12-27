from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
print(PROJECT_ROOT)
SKILLS_ROOT = PROJECT_ROOT / "skills"

SKILL_CATALOG = {
    "research-orchestrator": {
        "title": "Research Orchestrator",
        "description": "Coordinates the complete research workflow.",
        "path": "research-orchestrator/SKILL.md",
    },
    "discovery": {
        "title": "Company Discovery",
        "description": "Finds and prioritizes candidate research sources.",
        "path": "company-discovery/SKILL.md",
    },
    "fetch-extraction": {
        "title": "Fetch & Extraction",
        "description": "Retrieves authorized sources and extracts traceable evidence.",
        "path": "fetch-extraction/SKILL.md",
    },
    "summarization": {
        "title": "Summarization",
        "description": "Synthesizes evidence into balanced, structured findings.",
        "path": "summarization/SKILL.md",
    },
    "validation": {
        "title": "Validation",
        "description": "Checks factual fidelity, completeness, numerical integrity and traceability.",
        "path": "validation/SKILL.md",
    },
    "report-generation": {
        "title": "Report Generation",
        "description": "Creates a report from validated findings and sources.",
        "path": "report-generation/SKILL.md",
    },
}


def list_skills() -> dict:
    """Return the Skills available for the ChatGPT orchestrator."""
    return {
        "count": len(SKILL_CATALOG),
        "skills": [
            {"name": name, "title": item["title"], "description": item["description"]}
            for name, item in SKILL_CATALOG.items()
        ],
        "usage": "Call load_skill(name) to retrieve the full Markdown instructions.",
    }


def load_skill(name: str) -> dict:
    """Load one allow-listed SKILL.md and return its instructions as text."""
    normalized = name.strip().lower()
    # Backward-compatible alias for callers using the original folder name.
    if normalized == "company-discovery":
        normalized = "discovery"
    if normalized not in SKILL_CATALOG:
        raise ValueError(
            f"Unknown skill '{name}'. Available skills: {', '.join(SKILL_CATALOG)}"
        )

    path = (SKILLS_ROOT / SKILL_CATALOG[normalized]["path"]).resolve()
    if not path.is_relative_to(SKILLS_ROOT.resolve()):
        raise ValueError("Invalid skill path")
    if not path.is_file():
        raise FileNotFoundError(f"Skill file is missing: {normalized}")

    # Normalize leading whitespace so YAML front matter starts at byte zero.
    content = path.read_text(encoding="utf-8").lstrip()
    if not content.strip():
        raise ValueError(f"Skill file is empty: {normalized}")

    return {
        "name": normalized,
        "title": SKILL_CATALOG[normalized]["title"],
        "description": SKILL_CATALOG[normalized]["description"],
        "content_type": "text/markdown",
        "instructions": content,
    }