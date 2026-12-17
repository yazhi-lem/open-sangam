"""#150 M3: no new silent exception handler in the Avai package.

The audit behind #150 counted 33 handlers that swallowed errors with a bare
``pass`` / ``continue``. Seven were left on ``main`` and now log; this test keeps
the count at zero. A handler whose whole body is ``pass`` or ``continue`` fails
unless the line carries a written reason:

    except OSError:
        pass  # reason: best-effort cleanup, the lock is already released

so silence has to be argued for in the diff, not defaulted into.
"""

from __future__ import annotations

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
REASON_MARKER = "# reason:"


def _has_written_reason(line: str) -> bool:
    if REASON_MARKER not in line:
        return False
    return bool(line.split(REASON_MARKER, 1)[1].strip())


def silent_handlers(path: Path) -> list[int]:
    """Line numbers of ``except`` handlers that are only ``pass``/``continue``."""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    tree = ast.parse(source, filename=str(path))
    found: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler) or len(node.body) != 1:
            continue
        statement = node.body[0]
        if not isinstance(statement, (ast.Pass, ast.Continue)):
            continue
        if any(
            _has_written_reason(lines[lineno - 1])
            for lineno in (node.lineno, statement.lineno)
        ):
            continue
        found.append(statement.lineno)
    return found


def test_the_scanner_catches_a_silent_handler_and_honours_a_written_reason(tmp_path):
    """The guard has to be able to fail; pin both branches of the rule."""
    silent = tmp_path / "silent.py"
    silent.write_text("try:\n    x()\nexcept OSError:\n    pass\n", encoding="utf-8")
    assert silent_handlers(silent) == [4]

    explained = tmp_path / "explained.py"
    explained.write_text(
        "try:\n    x()\nexcept OSError:\n"
        "    pass  # reason: the cache is rebuilt on the next read\n",
        encoding="utf-8",
    )
    assert silent_handlers(explained) == []

    blank_reason = tmp_path / "blank_reason.py"
    blank_reason.write_text(
        "try:\n    x()\nexcept OSError:\n    pass  # reason:\n", encoding="utf-8"
    )
    assert silent_handlers(blank_reason) == [4], "an empty reason is not a reason"


def test_no_silent_exception_handlers_in_the_avai_package():
    offenders: list[str] = []
    for path in sorted(PACKAGE.rglob("*.py")):
        relative = path.relative_to(PACKAGE)
        if "tests" in relative.parts or any(part.startswith(".") for part in relative.parts):
            continue
        for lineno in silent_handlers(path):
            offenders.append(f"{relative.as_posix()}:{lineno}")
    assert offenders == [], (
        "exception handlers that swallow the error with pass/continue and give no "
        "reason (#150): " + ", ".join(offenders)
    )


def test_the_scanner_covers_the_package():
    """A vacuous pass would also be green if the scanner found no files."""
    scanned = [
        path
        for path in PACKAGE.rglob("*.py")
        if "tests" not in path.relative_to(PACKAGE).parts
        and not any(part.startswith(".") for part in path.relative_to(PACKAGE).parts)
    ]
    assert len(scanned) > 10, "the package scan is looking in the wrong place"
    assert PACKAGE / "callbacks.py" in scanned
