"""AT07: five skills, each limited to the engine and the tools it names, and every
engine command a skill mentions exists."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ["voice-corpus", "voice-survey", "voice-status", "voice-write", "voice-check"]
ENGINE = "Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *)"
OK_TOOLS = {ENGINE, "Read", "Write", "Edit", "AskUserQuestion", "WebSearch"}


def front(path):
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), path
    head = text.split("---\n", 2)[1]
    out = {}
    for line in head.splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip()
    return out, text


def test_five_skills_with_names_descriptions_and_limited_tools():
    found = sorted(p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists())
    assert found == sorted(SKILLS)
    for s in SKILLS:
        meta, _ = front(ROOT / "skills" / s / "SKILL.md")
        assert meta.get("name") == s
        assert len(meta.get("description", "")) >= 80, s
        tools = [t.strip() for t in re.split(r",\s*(?![^()]*\))", meta.get("allowed-tools", ""))]
        assert ENGINE in tools, s
        assert set(tools) <= OK_TOOLS, (s, set(tools) - OK_TOOLS)


def test_every_engine_command_named_in_a_skill_exists():
    seen = set()
    for s in SKILLS:
        _, text = front(ROOT / "skills" / s / "SKILL.md")
        for m in re.finditer(r"abloop(?:\"|`)?\s+([a-z]+)(?:\s+([a-z]+))?", text):
            cmd = [m.group(1)] + ([m.group(2)] if m.group(2) in
                                  {"new", "list", "add", "remove", "slots", "show", "record", "close"} else [])
            seen.add(tuple(cmd))
    assert ("round", "record") in seen and ("corpus", "add") in seen and ("lint",) in seen
    for cmd in sorted(seen):
        r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), *cmd, "--help"],
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, (cmd, r.stderr)


def test_the_survey_skill_keeps_the_question_neutral():
    _, text = front(ROOT / "skills" / "voice-survey" / "SKILL.md")
    assert "Never name the feature" in text
    for opt in ("`A`", "`B`", "`Either is fine`", "`Neither`"):
        assert opt in text


def test_format_notes_exist_for_each_format_the_write_skill_names():
    fm = ROOT / "skills" / "voice-write" / "formats"
    assert sorted(p.stem for p in fm.glob("*.md")) == ["blog-post", "email", "report", "short-post"]
