#!/usr/bin/env python3
"""Download pinned Lily assets with curl continuation and content verification.

No Python packages, credentials, model loading or service changes are required.
The default downloads only the small companion package, not the 107 GB base.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parents[2]


def digest(path, algorithm, git_blob=False):
    h = hashlib.new(algorithm)
    if git_blob:
        h.update(b"blob " + str(path.stat().st_size).encode() + b"\0")
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verified(path, item):
    if not path.is_file() or path.stat().st_size != item["size"]:
        return False
    if item.get("sha256"):
        return digest(path, "sha256") == item["sha256"]
    return digest(path, "sha1", git_blob=True) == item["git_blob_sha1"]


def destination(root, name):
    target = (root / name).resolve()
    if target != root and root not in target.parents:
        raise ValueError("Asset path escapes the output directory")
    return target


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--component", choices=["companion", "base", "all"], default="companion")
    p.add_argument("--output", type=Path, default=ROOT / "models")
    p.add_argument("--manifest", type=Path, default=ROOT / "assets.lock.json")
    p.add_argument("--endpoint", default=os.environ.get("HF_ENDPOINT", "https://huggingface.co"),
                   help="Public download endpoint, including https://hf-mirror.com")
    p.add_argument("--plan", action="store_true", help="List assets without downloading or hashing")
    p.add_argument("--verify-only", action="store_true", help="Hash local files without network access")
    args = p.parse_args()
    endpoint = args.endpoint.rstrip("/")
    if urlparse(endpoint).scheme != "https":
        p.error("Use an HTTPS endpoint")
    manifest = json.loads(args.manifest.read_text())
    items = [x for x in manifest["files"] if args.component == "all" or x["component"] == args.component]
    if not items:
        p.error("No assets selected")
    root = args.output.expanduser().resolve()
    total = sum(x["size"] for x in items)
    print(f"{len(items)} files, {total / 1e9:.3f} GB; output: {root}", flush=True)
    if args.plan:
        for x in items:
            destination(root, x["path"])
            print(f'{x["size"]:>12}  {x["path"]}')
        return 0
    failures = []
    for item in items:
        target = destination(root, item["path"])
        if verified(target, item):
            print("Verified, reuse:", target, flush=True)
            continue
        if args.verify_only:
            failures.append(item["path"])
            continue
        if target.exists():
            raise ValueError(f"Existing file failed verification; move it aside before continuing: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        if partial.exists() and partial.stat().st_size > item["size"]:
            raise ValueError(f"Partial file is too large; move it aside: {partial}")
        if not verified(partial, item):
            url = (endpoint + "/" + item["repo_id"] + "/resolve/" + item["revision"] +
                   "/" + quote(item["source_path"], safe="/"))
            print("Download/resume:", target, flush=True)
            subprocess.run(["curl", "--fail", "--location", "--continue-at", "-",
                            "--output", str(partial), "--create-dirs", url], check=True)
        if not verified(partial, item):
            raise ValueError(f"Downloaded file failed verification: {partial}")
        partial.replace(target)
    if failures:
        print("Missing or invalid files:\n" + "\n".join(failures), file=sys.stderr)
        return 1
    print("All selected assets verified.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
