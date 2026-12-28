#!/usr/bin/env python3
"""Fetch public pins, exercise Core in isolated containers and compare two new captures."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE.parent / "evidence" / "sources.json").read_text("utf-8"))
REPO = "AIGovDev/aigov-core"
ARCHIVE = "aigov-core-repro-b5c898ec-linux-x86_64.tar.gz"
HEAD = "be05d0169913d5410ec3ec11a75c5a4262fe89ac"
RELEASE = "https://github.com/AIGovDev/aigov-integrations/releases/download/core-repro-b5c898ec/"


def require(ok, tag):
    if not ok:
        raise ValueError(tag)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(argv, timeout=300):
    return subprocess.run(argv, check=True, stdout=subprocess.PIPE, timeout=timeout).stdout


def download(url, size):
    with urllib.request.urlopen(url, timeout=90) as r:
        data = r.read(size + 1)
    require(len(data) <= size, "download size")
    return data


def get_inputs(dest, public):
    pr, frozen = dest / "pr", dest / "input"
    pr.mkdir()
    frozen.mkdir()
    require(PINS["head"] == HEAD and PINS["release_url"] == RELEASE + ARCHIVE, "pins")
    archive = dest / ARCHIVE
    if public:
        archive.write_bytes(download(RELEASE + ARCHIVE, 10_000_000))
    else:
        run(["gh", "release", "download", "core-repro-b5c898ec", "-R", "AIGovDev/aigov-integrations",
             "--pattern", ARCHIVE, "--dir", str(dest)])
    require(sha(archive.read_bytes()) == PINS["release_sha256"], "release archive")
    manifest = PINS["internal_sha256"]
    require(len(manifest) == 12, "manifest size")
    seen = set()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            if member.isdir():
                continue
            name = member.name.removeprefix("./")
            require(member.isfile() and name not in seen and
                    name in {*manifest, "SHA256SUMS"}, "archive entry")
            target = (frozen / name).resolve()
            require(target.is_relative_to(frozen) and member.size <= 22_000_000, "archive scope")
            target.parent.mkdir(exist_ok=True)
            data = tar.extractfile(member).read()
            if name == "SHA256SUMS":
                entries = [s.split() for s in data.decode().splitlines()]
                require(len(entries) == 12 and {n.removeprefix("./"): h for h, n in entries} == manifest,
                        "release manifest")
            else:
                require(sha(data) == manifest[name], name)
            target.write_bytes(data)
            seen.add(name)
    require(seen == {*manifest, "SHA256SUMS"}, "incomplete archive")
    (frozen / "aigov_audit").chmod(0o755)
    for name in ("quickstart.sh", "run.py", "requirements.constraints.txt"):
        path = "examples/authorization-quickstart/" + name
        if public:
            data = download(f"https://raw.githubusercontent.com/{REPO}/{HEAD}/{path}", 30000)
        else:
            data = run(["gh", "api", "-H", "Accept: application/vnd.github.raw+json",
                        f"repos/{REPO}/contents/{path}?ref={HEAD}"])
        require(sha(data) == PINS["pr_sha256"][name], "PR " + name)
        require(data == (frozen / "quickstart" / name).read_bytes(), "release vs PR " + name)
        (pr / name).write_bytes(data)
    print("PASS  release hash, 12 members, 3 executable inputs against PR", flush=True)


def ci_files(dest):
    for name in ("reproducible-one", "reproducible-two"):
        here = dest / name
        run(["gh", "run", "download", "51625865546", "-R", REPO, "-n", name, "-D", str(here)])
        digests = {f.name: sha(f.read_bytes()) for f in here.iterdir() if f.is_file()}
        require(digests == PINS["ci"][name]["unpacked_files_measured"], name)
        for n, h in digests.items():
            key = "ORIGINAL-CI-SHA256SUMS" if n == "SHA256SUMS" else n
            require(h == PINS["internal_sha256"][key], "CI vs release " + key)
        print("PASS  CI contents vs release", name, flush=True)


def replay(dest):
    ctx = dest / "build"
    ctx.mkdir()
    shutil.copyfile(HERE / "Dockerfile", ctx / "Dockerfile")
    shutil.copyfile(dest / "pr" / "requirements.constraints.txt", ctx / "requirements.constraints.txt")
    image = run(["docker", "build", "--quiet", "--platform=linux/amd64", str(ctx)],
                timeout=1200).decode().strip().splitlines()[-1]
    require(image.startswith("sha256:"), "Docker build did not return image ID")
    opts = ["docker", "run", "--rm", "--platform", "linux/amd64", "--network", "none",
            "--read-only", "--user", "15001:15001", "--pids-limit", "196", "--memory", "1500m",
            "--cpus", "2", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=950m,mode=1777"]
    for src, dst in [(dest / "input", "/frozen"), (dest / "pr", "/pr"), (HERE, "/review")]:
        require("," not in str(src), "choose a path without commas")
        opts += ["--mount", f"type=bind,source={src},target={dst},readonly"]
    opts += [image]
    env = run(opts + ["bash", "-ec", "cd /opt/wheels; sha256sum --quiet -c /review/wheels.sha256; "
                      "python3 --version; /usr/lib/postgresql/17/bin/postgres --version; uname -m"])
    print("PASS  pinned wheels", env.decode().strip().replace("\n", " / "), flush=True)
    timings = {}
    for name, mode in [("baseline.log", "baseline"), ("matrix-A.jsonl", "matrix"), ("matrix-B.jsonl", "matrix")]:
        start = time.monotonic()
        data = run(opts + ["bash", "/review/inside.sh", mode])
        timings[name] = round(time.monotonic() - start, 3)
        (dest / name).write_bytes(data)
        print(name, json.loads(data.splitlines()[-1]), flush=True)
    verified = run(["node", str(HERE / "check.mjs"), str(dest)])
    require(json.loads(verified) == json.loads((HERE.parent / "evidence" / "reader.json").read_text("utf-8")),
            "normalized results differ from recorded findings")
    (dest / "reader.json").write_bytes(verified)
    (dest / "runtime.json").write_bytes((json.dumps(dict(image=image, environment=env.decode().splitlines(),
            wall_seconds=timings), indent=2) + "\n").encode())
    print("PASS  fresh normalized findings equal the saved reader output", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dest", type=Path, help="a new directory outside this package")
    ap.add_argument("--public", action="store_true", help="use public HTTPS downloads instead of GitHub CLI")
    ap.add_argument("--compare-ci", action="store_true", help="also download CI outputs via gh before they expire")
    a = ap.parse_args()
    target = a.dest.resolve()
    require(not target.is_relative_to(HERE.parent), "use a destination outside the evidence package")
    target.mkdir(parents=True, exist_ok=False)
    get_inputs(target, a.public)
    if a.compare_ci:
        ci_files(target)
    replay(target)
