"""The documents a stranger relies on: present, in the agreed shape, and every
engine command in the usage guide runs as written."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_files_exist():
    for f in ("README.md", "LICENSE", "NOTICE.md", "CHANGELOG.md", "CONTRIBUTING.md", "DESIGN.md",
              "docs/how-it-works.md", "docs/usage.md", "docs/build-on-this.md", "docs/adr/001-voice-pack.md"):
        assert (ROOT / f).exists(), f


def test_version_is_one_number_everywhere():
    from abloop import __version__
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())["plugins"][0]["version"]
    py = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M).group(1)
    assert __version__ == plugin == market == py == "0.1.0"
    assert "## 0.1.0" in (ROOT / "CHANGELOG.md").read_text()


def test_readme_has_the_shared_shape():
    text = (ROOT / "README.md").read_text()
    heads = [h.strip().lower() for h in re.findall(r"^## (.+)$", text, re.M)]
    for h in ("quickstart", "how it works", "what the tests prove", "limits and roadmap"):
        assert h in heads, h
    assert "/plugin install voicemaker@voicemaker" in text
    assert "```mermaid" in text


def test_how_it_works_headings():
    text = (ROOT / "docs" / "how-it-works.md").read_text()
    heads = [h.strip() for h in re.findall(r"^## (.+)$", text, re.M)]
    assert heads == ["The parts", "The corpus", "How a pair is checked", "The evidence rule", "The voice pack",
                     "What Claude does and what the engine does", "Limits"]


def test_every_engine_command_in_the_usage_guide_runs(tmp_path):
    home = tmp_path / "home"
    shutil.copytree(ROOT / "examples" / "persona" / "voice", home / "voices" / "mara")
    env = dict(os.environ, ABLOOP_HOME=str(home))
    text = (ROOT / "docs" / "usage.md").read_text()
    blocks = re.findall(r"```(?:sh|bash|console)\n(.*?)```", text, re.S)
    ran = 0
    for block in blocks:
        for line in block.splitlines():
            line = line.strip()
            if not line.startswith("bin/abloop"):
                continue
            want = 0
            m = re.search(r"#\s*exit (\d+)\s*$", line)
            if m:
                want = int(m.group(1))
                line = line[:m.start()].strip()
            args = shlex.split(line)[1:]
            r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), *args], cwd=str(ROOT),
                               capture_output=True, text=True, env=env, timeout=60)
            assert r.returncode == want, (line, r.returncode, r.stderr)
            ran += 1
    assert ran >= 8
