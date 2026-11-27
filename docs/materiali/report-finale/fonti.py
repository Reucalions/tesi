"""Resolve frozen report inputs from the compact, verified evidence bundle."""

import hashlib
import json
import shutil
import tarfile
import tempfile
from functools import lru_cache
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[3]
BUNDLE = ROOT / "evaluation/report-evidence"
_temporary = None


@lru_cache(maxsize=1)
def evidence_root():
    global _temporary
    index = json.loads((BUNDLE / "manifest.json").read_text())
    archive_path = BUNDLE / "sources.tar.gz"
    if hashlib.sha256(archive_path.read_bytes()).hexdigest() != index["archive_sha256"]:
        raise ValueError("Report evidence archive digest differs")
    _temporary = tempfile.TemporaryDirectory(prefix="tesi-report-evidence-")
    directory = Path(_temporary.name)
    found = set()
    with tarfile.open(archive_path, "r:gz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if (
                not member.isfile()
                or path.is_absolute()
                or ".." in path.parts
                or member.name in found
                or member.name not in index["files"]
            ):
                raise ValueError("Invalid report evidence member: " + member.name)
            destination = directory / member.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, destination.open("wb") as target:
                shutil.copyfileobj(source, target)
            if hashlib.sha256(destination.read_bytes()).hexdigest() != index["files"][member.name]:
                raise ValueError("Report evidence digest differs: " + member.name)
            found.add(member.name)
    if found != set(index["files"]):
        raise ValueError("Report evidence archive is incomplete")
    return directory


def source_path(relative):
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Expected a project-relative source")
    return (evidence_root() if relative.parts[0] == "output" else ROOT) / relative


def source_label(path):
    path = Path(path)
    if path.is_relative_to(evidence_root()):
        return str(path.relative_to(evidence_root()))
    return str(path.relative_to(ROOT))
