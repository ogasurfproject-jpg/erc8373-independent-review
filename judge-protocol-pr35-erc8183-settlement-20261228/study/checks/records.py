"""Read local Forge -vv output and check the entire deadline matrix."""
import csv
import itertools
import re
import sys
from pathlib import Path

TIMES = {"Reference": 1800086400, "Grace": 1800090000, "Bnb": 1700604800}
ROUTES = {"Reference": ["Direct", "Relay"], "Grace": ["Direct", "Relay"], "Bnb": ["Router"]}
OFFSETS = {"Before": -1, "At": 0, "After": 1, "RefundFirst": 0}
STATES = {2: "Submitted", 3: "Completed", 4: "Rejected", 5: "Expired"}
BUDGET = 5_000_000


def require(ok, label):
    if not ok:
        raise ValueError(label)


def parse(log):
    suite, key = None, None
    data = {}
    for line in log.splitlines():
        m = re.fullmatch(r"Ran \d+ tests for .*ReviewBoundary.t.sol:Review(\w+)", line)
        if m:
            suite, key = m[1], None
        m = re.match(r"\[PASS\] test_Review_(\w+)_(Yes|No)_(\w+)\(\)", line)
        if m:
            key = (suite, *m.groups())
            require(key not in data, ("duplicate", key))
            data[key] = {}
        m = re.fullmatch(r"  (\w+): (\d+)", line)
        if key and m:
            require(m[1] not in data[key], ("duplicate measurement", key, m[1]))
            data[key][m[1]] = int(m[2])
    require("40 tests passed, 0 failed, 0 skipped (40 total tests)" in log, "incomplete run")
    return data


def check(data):
    keys = [(suite, route, vote, order) for suite in ROUTES
            for route, vote, order in itertools.product(ROUTES[suite], ("Yes", "No"), OFFSETS)]
    require(set(data) == set(keys), "missing or additional scenarios")
    rows, results = [], {}
    for key in keys:
        suite, route, vote, order = key
        v = data[key]
        pre = order == "Before"
        ok = pre and vote == "Yes"
        after = order in ("At", "After")
        expected = dict(deadline=TIMES[suite], at=TIMES[suite] + OFFSETS[order],
                        final=3 if ok else 4 if pre else 5, returned=0 if ok else BUDGET,
                        paid=BUDGET if ok else 0, held=0)
        if after:
            expected["afterRefusal"] = 2
        if suite != "Bnb":
            expected["recorded"] = int(pre)
        require(v == expected, (key, v, expected))
        results[key] = tuple(v[x] for x in ("final", "returned", "paid", "held"))
        rows.append(dict(fixture=suite, route=route, answer=vote, schedule=order,
                         deadline=v["deadline"], executed_at=v["at"],
                         after_refusal_before_refund=STATES.get(v.get("afterRefusal"), ""),
                         terminal=STATES[v["final"]], client_returned=v["returned"],
                         provider_paid=v["paid"], escrow_held=v["held"],
                         evaluator_verdict_count=v.get("recorded", "")))
    for s in ROUTES:
        for r in ROUTES[s]:
            for a in ("Yes", "No"):
                require(results[s, r, a, "At"] == results[s, r, a, "RefundFirst"], (s, r, a))
            rejected, expired = results[s, r, "No", "Before"], results[s, r, "No", "At"]
            require(rejected[0] != expired[0] and rejected[1:] == expired[1:], (s, r))
    return rows


def write(rows, fp):
    writer = csv.DictWriter(fp, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    with Path(sys.argv[2]).open("w", encoding="utf-8", newline="") as fp:
        write(check(parse(Path(sys.argv[1]).read_text(encoding="utf-8"))), fp)
