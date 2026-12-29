"""Verify stored evidence offline. Python 3.10+ and no dependencies."""
import hashlib
import io
import json
from pathlib import Path
from records import check, parse, require, write

root = Path(__file__).resolve().parents[1]
e = root / "evidence"
pin = "c5640848bc48b12106c07ac2f2cca6b0f98f461c"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name):
    return json.loads((e / (name + ".json")).read_bytes())


def verify():
    manifest = (root / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    files = set()
    for line in manifest:
        digest, name = line.split("  ", 1)
        f = (root / name).resolve()
        require(f.is_relative_to(root) and f.is_file(), name)
        require(name not in files and sha(f) == digest, name)
        files.add(name)
    require({"README.md", "checks/verify.py", "checks/records.py", "checks/button.mjs",
             "checks/compare-clocks.mjs", "checks/ReviewBoundary.t.sol",
             "evidence/boundary.csv", "evidence/boundary.log", "evidence/test-runs.json",
             "evidence/button.json", "evidence/service-ui.json", "evidence/revision.json",
             "evidence/published-matrix.json"} <= files, "incomplete manifest")
    rev, runs = load("revision"), load("test-runs")
    require(pin == rev["head"] == rev["github"]["PRHeadAtObservation"] == runs["head"], "revision")
    for group, expected in [("upstream", (417, 0, 305)), ("review", (40, 0, 0))]:
        run = runs["foundry"][group]
        keys = ("passed", "failed", "skipped")
        require(tuple(run[k] for k in keys) == expected ==
                tuple(sum(s[k] for s in run["suites"]) for k in keys), group)
    for osname, p, f in [("ubuntu", 637, 0), ("windows", 635, 2)]:
        results = runs["node"][osname]["results"].values()
        require([sum(row[k] for row in results) for k in ("pass", "fail", "skipped")] == [p, f, 0], osname)
    require(runs["rvr"]["gate"] == "RVR_JUDGE_PROTOCOL_V0_PASS", "RVR")
    log = e / "boundary.log"
    require(sha(log) == runs["foundry"]["review"]["rawLogSHA256"], "Forge review log")
    buf = io.StringIO()
    data = parse(log.read_text(encoding="utf-8"))
    write(check(data), buf)
    require(buf.getvalue().encode() == (e / "boundary.csv").read_bytes(), "CSV replay")
    # Negative control. Identical balances must never justify replacing expiry with rejection.
    data["Reference", "Direct", "No", "At"]["final"] = 4
    try:
        check(data)
    except ValueError:
        pass
    else:
        raise ValueError("mislabelled terminal status was accepted")
    print("Verified 40 terminal records, 10 order pairs and 5 same-balance comparisons.")
    print("Negative control rejected a changed terminal status with the same balances.")
    c = load("service-ui")
    require(c["source"] == pin and list(range(65, -6, -1)) ==
            [r["secondsLeftChain"] for r in c["aligned"]], "clock sweep")
    require(set(runs["clockProbeSHA256"].values()) == {sha(e / "service-ui.json")}, "clock digests")
    require(set(runs["domProbeSHA256"].values()) == {sha(e / "button.json")}, "DOM digests")
    require([row["secondsLeftAtFinalCheck"] for row in c["settlement"]] == [61, 60, 31, 30, 29, 1, 0, -1], "final check")
    for r in c["settlement"]:
        allow = r["secondsLeftAtFinalCheck"] > 30
        require(r["signs"] == r["writes"] == int(allow) and
                r["judgeNow"] == ("judged" if allow else "expired"), r)
    require(len(c["clocks"]) == 6, "clock offsets")
    for r in c["aligned"] + c["clocks"]:
        left = min(r["secondsLeftChain"], r["secondsLeftBrowser"])
        start = left > 60
        require(r["signs"] == r["writes"] == int(start), r)
        require(r["offersRequest"] == (r["secondsLeftBrowser"] > 0), r)
        require(r["status"] == ("pending" if start else "expired"), r)
        require(r["precheck"] == ("ready" if start else "expired"), r)
        require(r["judgeNow"] == ("judged" if start else "expired"), r)
        require(r["offeredButDeclined"] == (r["offersRequest"] and not start), r)
    discrepancy = [r["secondsLeftChain"] for r in c["aligned"] if r["offeredButDeclined"]]
    require(discrepancy == c["offeredButDeclinedSeconds"] == list(range(60, 0, -1)), "count")
    buttons = load("button")
    require([r["seconds"] for r in buttons] == [61, 60, 31, 30, 1, 0, -1], "button schedule")
    for row in buttons:
        left = row["seconds"]
        require(row["status"] == "Submitted" and bool(row["button"]) == (left > 0), row)
        require(row["getResult"] == ("pending" if left > 60 else "expired"), row)
        if 0 < left <= 60:
            require(row["stillEnabled"] and row["answer"]["result"] == "expired" and row["answer"]["writes"] == 0, row)
        if left <= 0:
            require(row["refundText"], row)
    print("Confirmed the recorded UI mismatch at seconds 60 through 1 and four re-enabled buttons.")
    table = load("published-matrix")
    require([sum(r["checks"][i] == "fail" for r in table["columns"]) for i in range(6)] ==
            table["failCounts"] == [0, 8, 7, 0, 1, 7], "upstream table transcription")
    print(f"Verified {len(files)} local file digests. Evidence replay only. No live results inferred.")


if __name__ == "__main__":
    verify()
