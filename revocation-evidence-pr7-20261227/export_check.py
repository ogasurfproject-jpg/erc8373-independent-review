"""Compare unpacking a reconstructed run B export on the host's native filesystem."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("Run without -O.")
HERE = Path(__file__).resolve().parent
PR6 = "7078b16c9cdd5d6ff7a5191dcee42a563b101a79"
PR7 = "eeecc4f236c5cf2ff3a937a87762daec5394a6ee"
LOG_SHA = "ad8a3a912912d9f40c396ea1eb3f94438a2f2cd2128b7749797799787ab4a4d1"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def call(root, program, *args):
    proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8",
                           root / "umbrella" / program, *args], capture_output=True, timeout=60)
    assert not proc.stderr and proc.returncode in (0, 2), proc.stderr[:240]
    return proc.returncode, proc.stdout


def verify(root, rev):
    git = ["git", "--no-optional-locks", "-C", root]
    assert subprocess.check_output(git + ["rev-parse", "HEAD"]).decode().strip() == rev
    assert not subprocess.check_output(git + ["status", "--porcelain", "--untracked-files=no"])


def round_trip(root, rev):
    verify(root, rev)
    src = root / "runs/2026-12-15-b"
    original = (src / "receipts.jsonl").read_bytes()
    assert sha(original) == LOG_SHA
    info = json.loads((src / "run.json").read_bytes())
    export = {"v": "umbrella-evidence/1", "receipts": original.decode("utf-8"),
              "passkey_rp_id": info["rp_id"],
              "receipt_public_key": (src / "receipt-public-key.txt").read_text("ascii").strip(),
              "principal_passkey": (src / "principal-passkey.txt").read_text("ascii").strip()}
    with TemporaryDirectory() as td:
        bundle = Path(td) / "export.json"
        bundle.write_bytes(json.dumps(export).encode("utf-8"))
        dest = Path(td) / "exported"
        rc, _ = call(root, "unpack.py", bundle, src / "witness.json", info["agent"],
                     dest, info["witness_agent"])
        assert rc == 0
        restored = (dest / "receipts.jsonl").read_bytes()
        same = restored == original
        args = []
        if rev == PR7:
            for role in ("phone", "principal"):
                args.extend(["--" + role + "-key", root / "runs/keys" / (role + ".txt")])
        rc, data = call(root, "read_umbrella.py", dest, *args)
        result = json.loads(data)
        if rev == PR6 and os.name == "nt":
            assert restored == original.replace(b"\n", b"\r\n")
            assert not same and rc == 2 and "refused" in result
            outcome = result["refused"]
        else:
            assert same and rc == 0
            got = result["result"]["revocation_enforced"]
            assert got == json.loads((src / "expected.json").read_bytes())["revocation_enforced"]
            outcome = got["status"]
    verify(root, rev)
    return {"commit": rev, "log_bytes": len(restored), "log_sha256": sha(restored),
            "crlf": restored.count(b"\r\n"), "matches_input": same,
            "reader_exit": rc, "enforcement_or_refusal": outcome}


def published_runs(root):
    verify(root, PR7)
    runs = root / "runs"
    out = {}
    for name in ("2026-12-15-a", "2026-12-15-b", "2026-12-17-c"):
        args = ["--phone-key", runs / "keys/phone.txt",
                "--principal-key", runs / "keys/principal.txt"]
        if name.endswith("-c"):
            args += ["--gate-key", runs / "keys/gate-run-c.txt"]
        for suffix, flags in (("", args), (".no-keys", [])):
            file = name + ".reader-3600e8a" + suffix + ".json"
            rc, data = call(root, "read_umbrella.py", runs / name, *flags)
            assert rc == 0
            expected = (runs / "outputs" / file).read_bytes()
            assert json.loads(data) == json.loads(expected), file
            assert data.replace(b"\r\n", b"\n") == expected, file
            out[file] = sha(expected)
    verify(root, PR7)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python export_check.py PR6_CHECKOUT PR7_CHECKOUT")
    old, new = (Path(a).resolve() for a in sys.argv[1:])
    result = {"platform": sys.platform, "input_sha256": LOG_SHA,
              "pr6": round_trip(old, PR6), "pr7": round_trip(new, PR7),
              "published_outputs_lf": published_runs(new)}
    print(json.dumps(result, indent=2, sort_keys=True))
