"""Run the three fixed fixtures and all 81 verifier configurations against PR 7."""
import argparse
import base64
import csv
import hashlib
import io
import itertools
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("Run without -O. Assertions are part of the checks.")

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE / "original-pr6"
TARGET = "eeecc4f236c5cf2ff3a937a87762daec5394a6ee"
CLAIMS = ("revocation_issued", "revocation_enforced", "no_effect_after_revocation")
FILES = {"phone": "receipt-public-key.txt", "principal": "principal-passkey.txt",
         "witness": "witness-public-key.txt", "gate": "gate-public-key.txt"}
E, N, C = "ESTABLISHED", "NOT_ESTABLISHED", "CONTRADICTED"
STATES = ("MATCH", "MISSING", "DIFFERENT")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", root, *args],
                                   timeout=30).decode().strip()


def check_source(root, pins):
    assert git(root, "rev-parse", "HEAD") == TARGET
    assert not git(root, "status", "--porcelain", "--untracked-files=no")
    for spec in pins["scopes"].values():
        folder = root / spec["dir"]
        seen = {f.relative_to(folder).as_posix(): sha(f.read_bytes())
                for f in folder.rglob("*") if f.is_file()}
        assert seen == spec["files"], folder.name


def get_inputs(root):
    for line in (ORIGINAL / "SHA256SUMS").read_text("ascii").splitlines():
        expected, name = line.split("  ")
        assert sha((ORIGINAL / name).read_bytes()) == expected, name
    pins = json.loads((ORIGINAL / "pins.json").read_bytes())
    check_source(root, pins)
    out = subprocess.check_output(["node", ORIGINAL / "read-fixed.mjs", root], timeout=60)
    readings = json.loads(out)
    frozen = json.loads((ORIGINAL / "results.json").read_bytes())
    assert readings == frozen["independent"]
    assert sum(n for r in readings.values() for k, n in r.items()
               if k.endswith("_signatures")) == 39
    with (ORIGINAL / "policy.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 81
    for name in ("R0", "R5", "C"):
        cases = [r for r in rows if r["fixture"] == name]
        roles = ("principal", "phone", "gate" if name == "C" else "witness")
        assert len(cases) == 27
        assert {tuple(r[k] for k in roles) for r in cases} == set(itertools.product(STATES, repeat=3))
        for case, old in zip(cases, frozen["vk1_consumer"][name], strict=True):
            assert {k: case[k] for k in roles} == old["bindings"]
            assert [case[k] for k in CLAIMS] == old["reliance"]
            assert case["later_effect_observed"] == str(old["later_effect_observed"])
            assert case["open_session_observed"] == str(old["open_session_observed"])
    return pins, readings, rows


def prepare_keys(root, temp, pins):
    """External files simulate configured test keys. No new keys are created."""
    keys = {}
    for fixture, spec in pins["scopes"].items():
        for role, expected in spec["role_sha256"].items():
            source = root / spec["dir"] / FILES[role]
            keys[fixture, role] = (source, expected)
    keys["control", "witness"] = (root / "umbrella/altru-witness-public-key.txt",
                                   pins["witness_control_sha256"])
    files = {}
    for k, (source, fp) in keys.items():
        data = source.read_bytes().strip()
        assert sha(base64.urlsafe_b64decode(data + b"=" * (-len(data) % 4))) == fp
        files[k] = temp / ("-".join(k) + ".txt")
        files[k].write_bytes(data + b"\n")
    return files


def key_args(row, key_files):
    name = row["fixture"]
    alternate = "R5" if name == "R0" else "R0"
    replacements = {"principal": (alternate, "principal"), "phone": (alternate, "phone"),
                    "gate": ("R0", "witness"), "witness": ("control", "witness")}
    args = []
    for role in FILES:
        if row[role] in ("MISSING", "N/A"):
            continue
        selected = (name, role) if row[role] == "MATCH" else replacements[role]
        if row[role] == "DIFFERENT":
            assert key_files[selected].read_bytes() != key_files[name, role].read_bytes()
        args.extend(["--" + role + "-key", key_files[selected]])
    return args


def expected(row, raw):
    """Apply the stated PR 7 contract to the independent fixed observations."""
    for role in ("phone", "gate", "witness"):
        if row[role] == "DIFFERENT":
            return role, None
    phone = row["phone"] == "MATCH"
    principal = row["principal"] == "MATCH"
    gate = row["gate"] in ("N/A", "MATCH")
    signed = raw["anchor_covered"] and row["witness"] == "MATCH"
    observed = raw["raw_comparison"]
    statuses = [observed[0] if phone and principal else N,
                observed[1] if phone and gate else N,
                C if raw["after_effect_rows"] else observed[2] if phone and signed else N]
    return None, statuses


def invoke(root, folder, args):
    command = [sys.executable, "-I", "-B", "-X", "utf8", root / "umbrella/read_umbrella.py",
               folder, *args]
    p = subprocess.run(command, capture_output=True, timeout=60)
    assert p.returncode in (0, 2) and not p.stderr, (folder.name, p.returncode, p.stderr[:180])
    return p.returncode, json.loads(p.stdout)


def check_case(root, row, pins, readings, keys):
    name = row["fixture"]
    raw = readings[name]
    refusal, statuses = expected(row, raw)
    code, got = invoke(root, root / pins["scopes"][name]["dir"], key_args(row, keys))
    data = {k: row[k] for k in ("fixture", "principal", "phone", "witness", "gate")}
    data.update(exit=code, refused_role=refusal or "")
    data.update({"vk1_" + k: row[k] for k in CLAIMS})
    if refusal:
        assert code == 2 and set(got) == {"refused"}, (data, got.keys())
        reason = "witness-head.json: signature" if refusal == "witness" else refusal + "_key_conflicts"
        assert reason in got["refused"], (data, got)
        return data
    assert code == 0, data
    actual = [got["result"][k]["status"] for k in CLAIMS]
    assert actual == statuses, (data, actual, statuses)
    findings = [got["result"][k]["findings"] for k in CLAIMS]
    assert ("principal_key_conflicts" in findings[0]) == (row["principal"] == "DIFFERENT")
    assert ("principal_key_not_supplied" in findings[0]) == (row["principal"] == "MISSING")
    assert all(("phone_key_not_supplied" in part) == (row["phone"] == "MISSING") for part in findings)
    assert ("gate_key_not_supplied" in findings[1]) == (row["gate"] == "MISSING")
    assert ("open_session_not_tested" in findings[1]) == (name == "C")
    assert ("effect_after_revocation" in findings[2]) == bool(raw["after_effect_rows"])
    witness = got["time_evidence"]["witness"]
    assert witness["row"] == raw["anchor_row"]
    assert witness["under_signed_head"] == (raw["anchor_covered"] and row["witness"] == "MATCH")
    data.update(zip(CLAIMS, actual))
    data.update({"findings_" + k: "|".join(s) for k, s in zip(CLAIMS, findings)})
    data.update(anchor=witness["row"], covered=witness["under_signed_head"],
                different_from_vk1="|".join(k for k, v in zip(CLAIMS, actual) if v != row[k]))
    return data


def run(root):
    pins, readings, rows = get_inputs(root)
    with TemporaryDirectory() as tmp:
        keys = prepare_keys(root, Path(tmp), pins)
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(lambda r: check_case(root, r, pins, readings, keys), rows))
    check_source(root, pins)
    fields = list(dict.fromkeys(k for item in results for k in item))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
    return results, output.getvalue().encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--save", type=Path, help="Write a new CSV to an unused path.")
    args = parser.parse_args()
    results, content = run(args.checkout.resolve())
    if args.save:
        with args.save.open("xb") as out:
            out.write(content)
    else:
        assert content == (HERE / "pr7.csv").read_bytes(), "CSV differs from reference"
    print("39 signatures, 81 CLI comparisons against the PR 7 contract")
    print(sum(r["exit"] == 0 for r in results), "claim reports,",
          sum(r["exit"] == 2 for r in results), "expected refusals")
    print("SHA-256", sha(content))
