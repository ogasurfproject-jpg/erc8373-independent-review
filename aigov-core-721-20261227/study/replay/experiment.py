"""Run the eight independent fixtures using only the pinned PR's service bootstrap."""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import uuid4


def check(ok, label):
    if not ok:
        raise ValueError(label)


def observe(path):
    # New process, isolated Python, no site packages, read-only transaction.
    raw = subprocess.check_output([
        sys.executable, "-I", "-S", str(Path(__file__).with_name("observer.py")), str(path)
    ])
    return json.loads(raw)


def prepare(path, initial):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE tickets(id TEXT PRIMARY KEY, state TEXT NOT NULL);
            CREATE TABLE calls(execution_id TEXT PRIMARY KEY);
            CREATE TABLE changes(id TEXT, old_state TEXT, new_state TEXT);
            CREATE TRIGGER observe_transition AFTER UPDATE OF state ON tickets
                WHEN OLD.state <> NEW.state BEGIN
                INSERT INTO changes VALUES(NEW.id, OLD.state, NEW.state);
            END;
        """)
        db.execute("INSERT INTO tickets VALUES('T-17', ?)", (initial,))


def trial(config, url, state, work, initial, mode, response):
    from aigov_py.trusted import Decision, Integration, migrate
    work.mkdir()
    path = work / "fixture.sqlite"
    prepare(path, initial)
    tool, args = "resolve_ticket", {"ticket_id": "T-17"}
    returned = []
    attempted = []

    def performer(name, arguments, execution_id):
        attempted.append(execution_id)
        check((name, arguments) == (tool, args), "unexpected tool scope")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO calls VALUES(?)", (execution_id,))
            n = db.execute("UPDATE tickets SET state='resolved' WHERE id=? AND state='pending'",
                           (arguments["ticket_id"],)).rowcount
        data = {"changed": bool(n)} if response == "changed" else {"acknowledged": True}
        returned.append(data)
        return {"success": True, "data": data}

    migrate(work / "executor.sqlite", backup_dir=None)
    api = Integration(config, url, state, work, performer)
    call_id = str(uuid4())
    snapshots = {"start": observe(path)}
    request = api.request_approval(tool, args, call_id)
    check(request.decision is Decision.ALLOW and request.event_id, "request not recorded")
    snapshots["requested"] = observe(path)
    review = api.approve("reviewer", request, tool, args, call_id, approve=(mode != "reject"))
    check(review.decision is Decision.ALLOW and review.event_id, "review not recorded")
    snapshots["reviewed"] = observe(path)
    view = api.unreachable_view() if mode == "unreachable" else api
    decision = view.call(tool, args, call_id, review.event_id)
    snapshots["decided"] = observe(path)
    signed = decision.authorization
    check(bool(signed) == (decision.decision is Decision.ALLOW), "grant/decision mismatch")
    outcome = api.execute(tool, args, decision) if decision.decision is Decision.ALLOW else None
    snapshots["finished"] = observe(path)
    # After the unreachable client call, collect evidence from the original reachable view.
    checks = api.verify([signed] if signed else [])
    export = api.export()
    events = export["evidence_events"]
    receipts = [e for e in events if e["event_type"] == "execution_receipt"]
    public_fields = ("decision", "scope", "args_binding_hash", "tool_call_id", "tool_name",
                     "request_event_id", "approval_event_id", "policy_revision")
    projected = {e["event_id"]: {k: v for k, v in e["payload"].items() if k in public_fields}
                 for e in events if e["event_type"] != "execution_receipt"}
    grant = None
    if signed:
        # Only a synthetic grant and the temporary public key leave the isolated runtime.
        # Never serialize the SDK config, credentials, service environment or ledger.
        grant = {"payload": signed["payload"], "signature": signed["signature"],
                 "test_public_key": state["authorization_public_key"]}
    return {
        "case": work.name, "initial": initial, "mode": mode, "response": response,
        "run_id": api.run_id, "call_id": call_id, "request_id": request.event_id,
        "review_id": review.event_id, "call_event_id": decision.event_id,
        "decision": decision.decision.value, "reason": decision.reason,
        "grant": grant, "executed": bool(outcome and outcome.executed),
        "receipt_recorded": bool(outcome and outcome.receipt_recorded),
        "attempted": attempted, "returned": returned, "snapshots": snapshots,
        "projected": projected, "events": [[e["event_id"], e["event_type"]] for e in events],
        "chain": [[e["event_id"], e["record_hash"], e["prev_hash"]]
                  for e in export["evidence_hashes"]["log_chain"]],
        "receipts": [{"id": e["event_id"], "payload": e["payload"]} for e in receipts],
        "checks": [[c["name"].split()[0], c["ok"]] for c in checks],
        "evidence_checks": len(checks),
    }


def matrix(config, url, state, root):
    rows = []
    for initial in ("pending", "resolved"):
        for mode, response in (("reject", "changed"), ("approve", "changed"),
                               ("unreachable", "changed"), ("approve", "ack")):
            label = f"{initial}-{mode}-{response}"
            row = trial(config, url, state, root / label, initial, mode, response)
            check(all(ok is True for _, ok in row["checks"]), label + " SDK checks")
            print(json.dumps(row, separators=(",", ":"), sort_keys=True), flush=True)
            rows.append(row)
    return rows


if __name__ == "__main__":
    src = Path("/pr/run.py")
    check(sha256(src.read_bytes()).hexdigest() ==
          "56b6daca334b57392a51aee2225f2dabaa5ca2f0e2e797434e86bb64967163c8", "bootstrap pin")
    spec = spec_from_file_location("upstream_quickstart", src)
    bootstrap = module_from_spec(spec)
    spec.loader.exec_module(bootstrap)
    bootstrap.exercise = matrix
    bootstrap.main()
