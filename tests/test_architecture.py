# © 2026 Casey Koons. All rights reserved.
"""Machine-enforce the one rule: tek.core imports only stdlib + tek.core.

If this test fails, the spine has been contaminated with an adapter or an
external dependency. Fix the import, not this test.
"""
import ast
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "src" / "tek" / "core"
STDLIB = set(sys.stdlib_module_names)


def _core_files():
    return sorted(CORE.glob("*.py"))


def _is_allowed(top: str) -> bool:
    return top in STDLIB or top == "tek"


def test_core_dir_has_files():
    assert CORE.is_dir(), CORE
    assert _core_files()


def test_core_imports_only_stdlib_and_core():
    offenders = []
    for path in _core_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if not _is_allowed(top):
                        offenders.append((path.name, alias.name))
                    if alias.name.startswith("tek.") and not alias.name.startswith("tek.core"):
                        offenders.append((path.name, alias.name))
            elif isinstance(node, ast.ImportFrom):
                if node.level and node.level > 1:
                    offenders.append((path.name, f"relative level {node.level} escapes core"))
                mod = node.module or ""
                if node.level == 0 and mod:
                    top = mod.split(".")[0]
                    if not _is_allowed(top):
                        offenders.append((path.name, mod))
                    if mod.startswith("tek.") and not mod.startswith("tek.core"):
                        offenders.append((path.name, mod))
    assert not offenders, f"core must import only stdlib + tek.core; offenders: {offenders}"
