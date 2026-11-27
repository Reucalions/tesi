"""Explicit online acquisition; serving and indexing never access the network."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import httpx

LOCK_PATH = Path(__file__).parents[1] / "data/mitre-datasets-v1.lock.json"


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def snapshot_id(lock):
    return "sha256:" + sha256(canonical(lock))


def fetch(url):
    # TLS verification stays enabled. This function is never exposed as an agent tool.
    with httpx.Client(timeout=120, follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.content


def safe_path(root, name):
    path = root / name
    if Path(name).is_absolute() or ".." in Path(name).parts or path.is_symlink():
        raise ValueError("Unsafe dataset path")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Dataset escapes snapshot")
    return path


def verify_sources(root, lock):
    for source in lock["sources"]:
        path = safe_path(root, source["file"])
        raw = path.read_bytes()
        if len(raw) != source["size_bytes"] or sha256(raw) != source["sha256"]:
            raise ValueError(f"Dataset integrity mismatch: {source['file']}")


def download(root, lock):
    root.mkdir(parents=True, exist_ok=False)
    for source in lock["sources"]:
        raw = fetch(source["url"])
        if len(raw) != source["size_bytes"] or sha256(raw) != source["sha256"]:
            raise ValueError(f"Downloaded source differs from lock: {source['file']}")
        safe_path(root, source["file"]).write_bytes(raw)
    (root / "lock.json").write_bytes(canonical(lock))
    verify_sources(root, lock)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Download exact MITRE snapshot, verify, index")
    parser.add_argument("--lock", type=Path, default=LOCK_PATH)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument(
        "--from-snapshot", type=Path, help="Rebuild offline from verified source files"
    )
    args = parser.parse_args(argv)
    lock = json.loads(args.lock.read_bytes())
    if args.verify_only:
        verify_sources(args.output, lock)
    else:
        if args.from_snapshot is None:
            download(args.output, lock)
        else:
            verify_sources(args.from_snapshot, lock)
            args.output.mkdir(parents=True, exist_ok=False)
            for source in lock["sources"]:
                shutil.copyfile(
                    safe_path(args.from_snapshot, source["file"]),
                    safe_path(args.output, source["file"]),
                )
            (args.output / "lock.json").write_bytes(canonical(lock))
        from thesis_agents.knowledge.index import build_index

        build_index(args.output, lock)
    print(snapshot_id(lock))


if __name__ == "__main__":
    main()
