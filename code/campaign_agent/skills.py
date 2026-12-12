"""Skill files the agent reads at runtime (code/skills/*.md and the normalization guide code/skills.md)."""

from __future__ import annotations

import hashlib
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = CODE_ROOT / "skills"

# name -> (file, when to read it). agent_core.md is the system prompt itself.
SKILLS: dict[str, tuple[Path, str]] = {
    "question_families": (SKILLS_DIR / "question_families.md",
                          "Recurring request templates and how to answer each (read first for most cases)."),
    "allocation_constraints": (SKILLS_DIR / "allocation_constraints.md",
                               "How to turn the question's rules into optimizer instructions (filters, minimum outcomes, shared caps, booking blocks, signed terms, blocked pairs)."),
    "normalize_request": (CODE_ROOT / "skills.md",
                          "Team guide to normalizing a request into a CaseSpec, with the case_637 worked example."),
    "comparisons": (SKILLS_DIR / "comparisons.md",
                    "Analyze completed A/B tests and design proposed tests with cost and deadline checks."),
    "creative": (SKILLS_DIR / "creative.md",
                 "Inspect copy, images, video timelines and segment metrics; placement checks; peer ideas."),
    "write_plan": (SKILLS_DIR / "write_plan.md",
                   "Fields of submit_plan, evidence references and rationale style."),
}
KNOWLEDGE_PROMPTS = {"brief": SKILLS_DIR / "knowledge_brief.md", "media": SKILLS_DIR / "knowledge_media.md"}


def read_skill(name: str) -> str:
    if name not in SKILLS:
        raise KeyError(f"Unknown skill {name!r}. Available: {', '.join(SKILLS)}")
    return SKILLS[name][0].read_text(encoding="utf-8")


def skills_index() -> str:
    return "\n".join(f"- `{name}`: {why}" for name, (_, why) in SKILLS.items())


def system_prompt() -> str:
    core = (SKILLS_DIR / "agent_core.md").read_text(encoding="utf-8")
    return core.replace("{skills_index}", skills_index())


def version(*paths: Path) -> str:
    """Content hash of skill files: a change in a prompt invalidates the cached knowledge built with it."""
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]
