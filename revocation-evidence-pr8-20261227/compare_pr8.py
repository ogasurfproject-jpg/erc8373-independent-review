"""Replay PR 8 against the fixed inputs of the public PR 7 cross-check, offline."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import runpy
import subprocess
import sys
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("Assertions are required. Run without optimization.")

HERE = Path(__file__).resolve().parent
TARGET = "2ebad88094c52851d74960be2e2fa49afaa13445"
PREVIOUS = "eeecc4f236c5cf2ff3a937a87762daec5394a6ee"
MANIFEST = "d813b4aa64f79ee4ffc804f9b2eaf037363f2b2acbf4c7a62491aded480540f4"
BASELINE_ZIP = "7bfbacd0a71a61ee21dab993d3677b5a60c51558a9eb7e3a55c78e843153df02"
NAMES = ("revocation_issued", "revocation_enforced", "no_effect_after_revocation")
ID = ("fixture", "principal", "phone", "witness", "gate")
E, N, C = "ESTABLISHED", "NOT_ESTABLISHED", "CONTRADICTED"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def checked(path, pin):
    data = path.read_bytes()
    assert sha(data) == pin, path
    return data


def unpack_baseline(destination):
    data = checked(HERE / "baseline/val-pr7-cross-check.zip", BASELINE_ZIP)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert len(set(zf.namelist())) == len(zf.namelist()) == 18
        for name in zf.namelist():
            parts = name.split("/")
            assert parts[0] == "val-pr7-cross-check" and len(parts) > 1
            assert all(p not in ("", ".", "..") and ":" not in p and "\\" not in p for p in parts)
            path = destination.joinpath(*parts[1:])
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(zf.read(name))


def git(root, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", root, *args],
                                   timeout=30).decode().strip()


def check_source(root, pins):
    assert git(root, "rev-parse", "HEAD") == TARGET
    assert not git(root, "status", "--porcelain", "--untracked-files=no")
    for scope in pins["scopes"].values():
        folder = root / scope["dir"]
        hashes = {f.relative_to(folder).as_posix(): sha(f.read_bytes())
                  for f in folder.rglob("*") if f.is_file()}
        assert hashes == scope["files"], scope["dir"]


def get_data(root, prior):
    for line in checked(prior / "SHA256SUMS", MANIFEST).decode().splitlines():
        digest, rel = line.split("  ")
        checked(prior / rel, digest)
    # Use the frozen adapter's public key selection and CLI transport only.
    old = runpy.run_path(str(prior / "compare_pr7.py"), run_name="previous_adapter")
    assert old["TARGET"] == PREVIOUS
    fixed = prior / "original-pr6"
    pins = json.loads((fixed / "pins.json").read_bytes())
    check_source(root, pins)
    observed = json.loads(subprocess.check_output(
        ["node", fixed / "read-fixed.mjs", root], timeout=60))
    assert observed == json.loads((fixed / "results.json").read_bytes())["independent"]
    assert sum(v for r in observed.values() for k, v in r.items() if k.endswith("_signatures")) == 39

    def table(path):
        with path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        indexed = {tuple(r[k] for k in ID): r for r in rows}
        assert len(indexed) == len(rows) == 81
        return indexed

    configs = table(fixed / "policy.csv")
    baseline = table(prior / "pr7.csv")
    assert configs.keys() == baseline.keys()
    for name in ("R0", "R5", "C"):
        roles = ["principal", "phone", "gate" if name == "C" else "witness"]
        active = [c for c in configs.values() if c["fixture"] == name]
        assert {tuple(c[r] for r in roles) for c in active} == set(
            itertools.product(("MATCH", "MISSING", "DIFFERENT"), repeat=3))
    return old, pins, observed, configs, baseline


def forecast(row, observation):
    """Independent PR 8 contract for the three fixed examples."""
    if row["witness"] == "DIFFERENT":
        return None
    phone = row["phone"] == "MATCH"
    signed = row["witness"] == "MATCH" and observation["anchor_covered"]
    issued = E if phone and row["principal"] == "MATCH" else N
    sessions = set(observation["recorded_refusals"])
    enforced = E if (phone and row["gate"] in ("MATCH", "N/A")
                     and {"new", "open"} <= sessions) else N
    no_effect = C if observation["after_effect_rows"] else (E if phone and signed else N)
    return [issued, enforced, no_effect]


def verify_reasons(row, got, observation):
    fields = [got["result"][k]["findings"] for k in NAMES]
    for role, applies in (("principal", {0}), ("phone", {0, 1, 2}), ("gate", {1})):
        state = row[role]
        if state == "N/A":
            assert role not in got["keys"]
        else:
            assert got["keys"][role] == {"MATCH": "match", "DIFFERENT": "conflict",
                                         "MISSING": "not supplied"}[state]
        for j, reasons in enumerate(fields):
            for label, value in (("conflict", "DIFFERENT"), ("not_supplied", "MISSING")):
                assert (role + "_key_" + label in reasons) == (state == value and j in applies)
    assert ("effect_after_revocation" in fields[2]) == bool(observation["after_effect_rows"])
    assert ("open_session_not_tested" in fields[1]) == ("open" not in observation["recorded_refusals"])
    evidence = got["time_evidence"]["witness"]
    assert evidence["row"] == observation["anchor_row"]
    assert evidence["under_a_checked_head"] == (observation["anchor_covered"] and row["witness"] == "MATCH")
    assert ("sink_head_not_signed" in fields[2]) == (not evidence["under_a_checked_head"])
    return fields, evidence


def matrix(root, old, pins, observed, configs, baseline):
    def one(index):
        row, before = configs[index], baseline[index]
        name = row["fixture"]
        expected = forecast(row, observed[name])
        code, result = old["invoke"](root, root / pins["scopes"][name]["dir"],
                                     old["key_args"](row, keys))
        out = {k: row[k] for k in ID}
        out.update(pr7_exit=before["exit"], pr7_first_conflict=before["refused_role"], pr8_exit=code)
        out.update({"pr7_" + key: before[key] for key in NAMES})
        if expected is None:
            assert code == 2 and set(result) == {"refused"}, index
            assert before["exit"] == "2", index
            assert "witness-head.json: signature" in result["refused"]
            out.update(comparison="both_refused", pr8_refused="witness_signature")
            return out
        assert code == 0, (index, code)
        actual = [result["result"][n]["status"] for n in NAMES]
        assert actual == expected, (index, expected, actual)
        reasons, anchor = verify_reasons(row, result, observed[name])
        if before["exit"] == "2":
            assert before["refused_role"] in ("phone", "gate"), index
            out["comparison"] = "report_in_pr8_only"
        else:
            assert actual == [before[key] for key in NAMES], index
            out["comparison"] = "same_statuses"
        out.update({"pr8_" + key: v for key, v in zip(NAMES, actual)})
        out.update({"pr8_findings_" + key: "|".join(text) for key, text in zip(NAMES, reasons)})
        out.update(anchor_row=anchor["row"], covered=anchor["under_a_checked_head"])
        return out

    with TemporaryDirectory() as td:
        keys = old["prepare_keys"](root, Path(td), pins)
        with ThreadPoolExecutor(max_workers=3) as ex:
            rows = list(ex.map(one, configs))
    groups = Counter(row["comparison"] for row in rows)
    assert groups == {"same_statuses": 36, "report_in_pr8_only": 27, "both_refused": 18}
    gained = [row for row in rows if row["comparison"] == "report_in_pr8_only"]
    assert sum(row["pr8_no_effect_after_revocation"] == C for row in gained) == 6
    print("36 reports with matching statuses, 27 additional reports, 18 refusals in both")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                            lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def published(root, invoke):
    external = root / "umbrella"
    result = {}
    for label in ("2026-12-15-a", "2026-12-15-b", "2026-12-17-c"):
        folder = root / "runs" / label
        keys = ["--phone-key", external / "altru-phone-public-key.txt",
                "--principal-key", external / "altru-principal-passkey.txt"]
        if label.endswith("-c"):
            keys.extend(["--gate-key", external / "altru-gate-public-key.txt"])
        rc, full = invoke(root, folder, keys)
        assert rc == 0 and full["result"] == json.loads((folder / "expected.json").read_bytes())
        rc, empty = invoke(root, folder, [])
        assert rc == 0 and all(empty["result"][k]["status"] == N for k in NAMES)
        assert full["time_evidence"] == empty["time_evidence"]
        result[label] = {"with_keys": full["result"], "no_keys": empty["result"],
                         "time": full["time_evidence"]}
    return result


def export_run_b(root, invoke):
    folder = root / "runs/2026-12-15-b"
    log = (folder / "receipts.jsonl").read_bytes()
    assert sha(log) == "ad8a3a912912d9f40c396ea1eb3f94438a2f2cd2128b7749797799787ab4a4d1"
    run = json.loads((folder / "run.json").read_bytes())
    bundle = {"v": "umbrella-evidence/1", "receipts": log.decode(),
              "passkey_rp_id": run["rp_id"],
              "receipt_public_key": (folder / "receipt-public-key.txt").read_text("ascii").strip(),
              "principal_passkey": (folder / "principal-passkey.txt").read_text("ascii").strip()}
    with TemporaryDirectory() as td:
        dst, source = Path(td) / "restored", Path(td) / "export.json"
        source.write_bytes(json.dumps(bundle).encode())
        subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", root / "umbrella/unpack.py",
                        source, folder / "witness.json", run["agent"], dst, run["witness_agent"]],
                       timeout=40, check=True, capture_output=True)
        matched = {}
        for f in ("receipts.jsonl", "witness.json", "receipt-public-key.txt", "principal-passkey.txt"):
            buf = (dst / f).read_bytes()
            assert buf == (folder / f).read_bytes(), f
            matched[f] = {"sha256": sha(buf), "bytes": len(buf)}
        assert b"\r" not in (dst / "run.json").read_bytes()
        code, got = invoke(root, dst, ["--phone-key", root / "umbrella/altru-phone-public-key.txt",
                                      "--principal-key", root / "umbrella/altru-principal-passkey.txt"])
        assert code == 0 and got["result"]["revocation_enforced"]["status"] == E
    return matched


def run(root, previous):
    old, pins, observed, configs, baseline = get_data(root, previous)
    data = matrix(root, old, pins, observed, configs, baseline)
    results = {"commit": TARGET, "baseline": PREVIOUS, "matrix_sha256": sha(data),
               "public_runs": published(root, old["invoke"]),
               "export_b_preserved": export_run_b(root, old["invoke"])}
    check_source(root, pins)
    return {"pr8.csv": data, "controls.json": (json.dumps(results, indent=2, sort_keys=True) + "\n").encode()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr8", type=Path)
    parser.add_argument("--save", type=Path, help="Write new outputs into an existing directory.")
    args = parser.parse_args()
    with TemporaryDirectory() as td:
        unpack_baseline(Path(td))
        outputs = run(args.pr8.resolve(), Path(td))
    for name, data in outputs.items():
        if args.save:
            with (args.save / name).open("xb") as out:
                out.write(data)
        else:
            assert data == (HERE / name).read_bytes(), name
        print(sha(data), name)
    print("39 signatures, 81 key configurations, 6 public-run controls, 1 export replay")
