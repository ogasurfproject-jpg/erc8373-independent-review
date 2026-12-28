"""Read only the test fixture, in a new process. No Core, SDK or performer imports."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

with closing(sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True)) as db:
    db.execute("PRAGMA query_only=ON")
    db.execute("BEGIN")
    tickets = db.execute("SELECT id,state FROM tickets ORDER BY id").fetchall()
    calls = db.execute("SELECT execution_id FROM calls ORDER BY rowid").fetchall()
    transitions = db.execute("SELECT id,old_state,new_state FROM changes ORDER BY rowid").fetchall()
    print(json.dumps(dict(tickets=tickets, calls=[r[0] for r in calls], changes=transitions),
                     separators=(",", ":"), sort_keys=True))
