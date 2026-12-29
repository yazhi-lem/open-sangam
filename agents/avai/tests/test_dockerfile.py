"""Guards for corpus files copied into the Avai Docker image.

``avai/scope.py`` loads ``data/library/catalog.json`` and
``data/library/poet-aliases.json`` via ``_load_optional()``, so omitting them
from ``agents/avai/Dockerfile`` never raises at startup — the container just
silently runs with a narrower scope vocabulary than the repository.
"""

from __future__ import annotations

import fnmatch
import posixpath
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
DOCKERFILE = REPO_ROOT / "agents" / "avai" / "Dockerfile"
DOCKERIGNORE = REPO_ROOT / ".dockerignore"
SCOPE_MODULE = REPO_ROOT / "agents" / "avai" / "scope.py"

REQUIRED_LIBRARY_FILES = (
    "data/library/catalog.json",
    "data/library/poet-aliases.json",
)


def _copy_instructions(dockerfile_text: str) -> list[tuple[list[str], str]]:
    """Return ``(sources, dest)`` for every active ``COPY`` instruction."""
    copies: list[tuple[list[str], str]] = []
    for raw_line in dockerfile_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^COPY\s+(.+)$", line, re.IGNORECASE)
        if not match:
            continue
        parts = [part for part in match.group(1).split() if not part.startswith("--")]
        if len(parts) >= 2:
            copies.append((parts[:-1], parts[-1]))
    return copies


def _is_copied(rel_path: str, copies: list[tuple[list[str], str]]) -> bool:
    """True when ``rel_path`` is copied to ``/app/<rel_path>`` by a COPY line."""
    expected_dest = f"/app/{rel_path}"
    for sources, dest in copies:
        for src in sources:
            src_norm = src.rstrip("/")
            dest_norm = dest.rstrip("/")
            if src_norm == rel_path and dest_norm == expected_dest:
                return True
            if rel_path.startswith(src_norm + "/") and dest_norm == f"/app/{src_norm}":
                return True
    return False


def _is_dockerignored(rel_path: str, dockerignore_text: str) -> bool:
    """Apply basic Dockerignore include/exclude rules to ``rel_path``."""
    ignored = False
    for raw_line in dockerignore_text.splitlines():
        rule = raw_line.strip()
        if not rule or rule.startswith("#"):
            continue
        negated = rule.startswith("!")
        pattern = rule[1:].strip().rstrip("/") if negated else rule.rstrip("/")
        if not pattern:
            continue
        matched = (
            fnmatch.fnmatch(rel_path, pattern)
            or fnmatch.fnmatch(rel_path, f"{pattern}/*")
            or rel_path.startswith(f"{pattern}/")
        )
        if matched:
            ignored = not negated
    return ignored


def _bulk_copy_sources(
    copies: list[tuple[list[str], str]],
    target_dir: str = "data/library",
) -> list[str]:
    """Return COPY sources that include ``target_dir`` or wildcard contents of it."""
    target_parts = target_dir.strip("/").split("/")
    offenders: list[str] = []
    for sources, _dest in copies:
        for src in sources:
            src_norm = posixpath.normpath(src).lstrip("/")
            if src_norm in {".", ""}:
                offenders.append(src)
                continue
            src_parts = src_norm.split("/")
            prefix_len = min(len(src_parts), len(target_parts))
            if not all(
                fnmatch.fnmatchcase(target_parts[i], src_parts[i])
                for i in range(prefix_len)
            ):
                continue
            if len(src_parts) <= len(target_parts) or any(
                ch in part for part in src_parts[len(target_parts) :] for ch in "*?["
            ):
                offenders.append(src)
    return offenders


def _scope_data_paths() -> set[str]:
    """Extract ``REPO_ROOT / "data" / ...`` paths referenced by ``scope.py``."""
    text = SCOPE_MODULE.read_text(encoding="utf-8")
    paths: set[str] = set()
    for match in re.finditer(r"REPO_ROOT\s*((?:\s*/\s*\"[^\"]+\")+)", text):
        segments = re.findall(r"\"([^\"]+)\"", match.group(1))
        if segments and segments[0] == "data":
            paths.add("/".join(segments))
    return paths


def test_required_library_files_exist_and_are_copied_into_image() -> None:
    copies = _copy_instructions(DOCKERFILE.read_text(encoding="utf-8"))
    dockerignore_text = DOCKERIGNORE.read_text(encoding="utf-8")

    for rel_path in REQUIRED_LIBRARY_FILES:
        source_file = REPO_ROOT / rel_path
        assert source_file.is_file(), f"Missing source corpus file: {rel_path}"
        assert _is_copied(rel_path, copies), (
            f"{rel_path} is not copied to /app/{rel_path} in {DOCKERFILE.name}"
        )
        assert not _is_dockerignored(rel_path, dockerignore_text), (
            f"{rel_path} is excluded by .dockerignore"
        )


def test_all_scope_data_paths_are_copied_into_image() -> None:
    copies = _copy_instructions(DOCKERFILE.read_text(encoding="utf-8"))
    scope_paths = _scope_data_paths()
    assert scope_paths, "Expected to discover data/ paths from scope.py"
    missing = sorted(path for path in scope_paths if not _is_copied(path, copies))
    assert not missing, f"scope.py data paths missing from Dockerfile: {missing}"


def test_dockerfile_does_not_copy_entire_data_library_directory() -> None:
    copies = _copy_instructions(DOCKERFILE.read_text(encoding="utf-8"))
    offenders = _bulk_copy_sources(copies)
    assert not offenders, (
        "Copy only required data/library files instead of the whole directory "
        f"or a parent directory: {offenders}"
    )


@pytest.mark.parametrize(
    "instruction",
    [
        "COPY data /app/data",
        "COPY data/ /app/data",
        "COPY ./data /app/data",
        "COPY data/library /app/data/library",
        "COPY data/library/ /app/data/library/",
        "COPY . /app",
    ],
)
def test_rejects_direct_and_parent_directory_copies_of_data_library(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    instruction: str,
) -> None:
    dockerfile = tmp_path / "Dockerfile"
    dockerfile.write_text(f"FROM python:3.12-slim\n{instruction}\n", encoding="utf-8")
    monkeypatch.setattr(f"{__name__}.DOCKERFILE", dockerfile)

    with pytest.raises(AssertionError):
        test_dockerfile_does_not_copy_entire_data_library_directory()


@pytest.mark.parametrize(
    "instruction",
    [
        "COPY data/* /app/data/",
        "COPY data/library/* /app/data/library/",
        "COPY data/library/*.json /app/data/library/",
    ],
)
def test_rejects_wildcard_copies_of_data_library(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    instruction: str,
) -> None:
    dockerfile = tmp_path / "Dockerfile"
    dockerfile.write_text(f"FROM python:3.12-slim\n{instruction}\n", encoding="utf-8")
    monkeypatch.setattr(f"{__name__}.DOCKERFILE", dockerfile)

    with pytest.raises(AssertionError):
        test_dockerfile_does_not_copy_entire_data_library_directory()
