"""What a newcomer meets first: lint before a pack exists, status wording, and the
README and usage guide saying what they must."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ABLOOP = [sys.executable, str(ROOT / "bin" / "abloop")]


def run(home, *args):
    r = subprocess.run(ABLOOP + list(args), capture_output=True, text=True,
                       env=dict(os.environ, ABLOOP_HOME=str(home)), timeout=60)
    return r.returncode, r.stdout, r.stderr


def test_lint_refuses_a_voice_whose_pack_was_never_built(tmp_path):
    shutil.copytree(ROOT / "examples" / "persona" / "voice", tmp_path / "voices" / "mara")
    rc, out, err = run(tmp_path, "lint", "--voice", "mara", str(ROOT / "examples/persona/drafts/breaks-rules.md"))
    assert rc == 2 and "learn" in err


def test_lint_on_a_new_voice_passes_with_a_warning(tmp_path):
    run(tmp_path, "voice", "new", "fresh")
    rc, out, err = run(tmp_path, "lint", "--voice", "fresh", str(ROOT / "examples/persona/drafts/breaks-rules.md"))
    data = json.loads(out)
    assert rc == 0 and data["rules_checked"] == 0 and "no rules yet" in data["warning"]


def test_status_explains_settled_counts(tmp_path):
    shutil.copytree(ROOT / "examples" / "persona" / "voice", tmp_path / "voices" / "mara")
    rc, out, err = run(tmp_path, "status", "--voice", "mara")
    assert "no preference counts as settled" in out


def test_readme_says_what_voicemaker_is_not():
    text = (ROOT / "README.md").read_text().lower()
    for phrase in ("no model is trained", "not proven", "never sent anywhere", "not to copy"):
        assert phrase in text, phrase


def test_usage_tells_the_reader_how_to_get_the_persona():
    text = (ROOT / "docs" / "usage.md").read_text()
    assert "cp -R examples/persona/voice" in text


def test_bad_input_gets_a_plain_error_not_a_traceback(tmp_path):
    run(tmp_path, "voice", "new", "v")
    run(tmp_path, "round", "new", "--voice", "v")
    cases = [("lint", "--voice", "v", str(tmp_path / "missing.md")),
             ("corpus", "add", "--voice", "v", "--list", str(tmp_path / "missing.txt")),
             ("stats", str(tmp_path / "missing"))]
    for args in cases:
        rc, out, err = run(tmp_path, *args)
        assert rc == 2 and err.startswith("error:") and "Traceback" not in err, (args, err)
    for stdin in ("not json", '{"a": "only one draft"}'):
        r = subprocess.run(ABLOOP + ["round", "add", "--voice", "v", "--item", "r1-01", "--a-file", "-"], input=stdin,
                           capture_output=True, text=True, env=dict(os.environ, ABLOOP_HOME=str(tmp_path)), timeout=60)
        assert r.returncode == 2 and "JSON object" in r.stderr and "Traceback" not in r.stderr, r.stderr
