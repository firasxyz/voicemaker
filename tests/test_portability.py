"""The engine imports only the standard library (CI runs this on Python 3.9 and 3.13)."""
import ast
import importlib.util
import sys
import sysconfig
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"


def imported_modules():
    names = set()
    for f in SRC.rglob("*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names.add(node.module.split(".")[0])
    return names - {"abloop", "__future__"}


def is_stdlib(name):
    if name in sys.builtin_module_names:
        return True
    spec = importlib.util.find_spec(name)
    if spec is None or spec.origin is None:
        return False
    if spec.origin in ("built-in", "frozen"):
        return True
    std = sysconfig.get_paths()["stdlib"]
    return spec.origin.startswith(std) and "site-packages" not in spec.origin


def test_only_standard_library():
    bad = sorted(n for n in imported_modules() if not is_stdlib(n))
    assert bad == [], bad


def test_engine_runs_on_this_python():
    assert sys.version_info >= (3, 9)


def test_only_the_corpus_module_touches_the_network():
    """One way out to the network: every fetch goes through corpus.py's opener."""
    net = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "asyncio"}
    for f in SRC.rglob("*.py"):
        if f.name == "corpus.py":
            continue
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            assert not [n for n in names if n.split(".")[0] in net], (f.name, names)
