"""Recompute the evidence and compare every output to the saved reference."""
import csv
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

from matrix import (COMMIT, TREE, HERE, folders, CLAIMS, WITNESSES, LABELS,
                    require, settings, stage_keys, source_guard, collect)
from controls import controls, observations
from diagnostics import classify, diagnostic, REASON
from dependence import ablate, test_bound


def digest(b):
    return hashlib.sha256(b).hexdigest()


def as_json(x):
    return (json.dumps(x, sort_keys=True, ensure_ascii=True, indent=2)+"\n").encode()


def as_csv(rows):
    stream=io.StringIO(newline="")
    out=csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    return stream.getvalue().encode("utf-8")


def extract(key,record):
    """A blank claim cell means the CLI issued no result. Include a digest over the full outcome."""
    body=record["body"]
    full=json.dumps(record,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    row=dict(zip(LABELS,key))
    row.update(exit=record["exit"],refused=body.get("refused"))
    for c in CLAIMS:
        r=body.get("result",{}).get(c)
        row[c]=r["status"] if r else None
        row["findings_"+c]="|".join(r["findings"]) if r else None
    w=body.get("time_evidence",{}).get("witness") or {}
    row.update(witness_key=body.get("keys",{}).get("witness"),anchor_row=w.get("row"),
               covered=w.get("under_a_checked_head"),
               time_witnessed=body.get("derived_input",{}).get("revocation",{}).get("time_witnessed"),
               normalized_outcome_sha256=digest(full))
    return row


def previous_key(row):
    mapping={"MATCH":"SAMPLE","MISSING":"ABSENT","DIFFERENT":"OTHER","N/A":"ABSENT"}
    return row["fixture"],row["principal"],row["phone"],row["gate"],mapping[row["witness"]]


def compare_prior(rows):
    raw=(HERE/"prior-pr8.csv").read_bytes()
    require(digest(raw)=="da97994e14d1de4a3a0a76332b0b4c990f3cac022369e0e75790a2a519d05c8a","PR 8 input")
    seen=set()
    refusals=0
    for old in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        k=previous_key(old)
        require(k not in seen,k)
        seen.add(k)
        found=rows[k]
        require(found["exit"]==int(old["pr8_exit"]),k)
        if found["exit"]==2:
            require(old["pr8_refused"]=="witness_signature" and found["refused"]==REASON,k)
            refusals+=1
            continue
        for c in CLAIMS:
            for col in (c,"findings_"+c):
                require(found[col]==old["pr8_"+col],(k,col))
        for field in ("anchor_row","covered"):
            require(str(found[field])==old[field],(k,field))
    require((len(seen),refusals)==(81,18),"prior coverage")
    return dict(rows=len(seen),reports=len(seen)-refusals,refusals=refusals)


def delta(first,last,field):
    return [int(first[c][field]!=last[c][field]) for c in CLAIMS]


def summarize_groups(recs):
    require(set(recs)==set(settings()),"incomplete or extra trial")
    counts=Counter()
    groups=list(dict.fromkeys(k[:-1] for k in settings()))
    for group in groups:
        a,b,c=[recs[group+(w,)] for w in WITNESSES]
        if not group[0].startswith("R"):
            require(a==b==c and a["exit"]==0,group)
            require(a["body"]["keys"]["witness"]=="no signed head",group)
            counts["groups_without_head_identical"]+=1
            continue
        require((a["exit"],b["exit"],c["exit"])==(0,0,2),group)
        require(c["body"]=={"refused":REASON},group)
        for sample,checked in [(a,True),(b,False)]:
            body=sample["body"]
            w=body["time_evidence"]["witness"]
            require(w["row"]==3 and w["under_a_checked_head"] is checked,group)
            require(body["derived_input"]["revocation"]["time_witnessed"] is True,group)
        first=a["body"]["result"]
        second=b["body"]["result"]
        require(all(first[claim]==second[claim] for claim in CLAIMS[:2]),group)
        counts["signed_groups"]+=1
        counts["first_two_results_equal_sample_vs_absent"]+=1
        counts["claim3_status_changes_sample_vs_absent"]+=delta(first,second,"status")[2]
        counts["claim3_contradicted_with_absent_pin"]+=int(second[CLAIMS[2]]["status"]=="CONTRADICTED")
    require(list(counts[x] for x in ("groups_without_head_identical","signed_groups",
            "claim3_status_changes_sample_vs_absent","claim3_contradicted_with_absent_pin"))==[45,45,12,9],
            "pair counts")
    return dict(counts)


def dependency(root,recs):
    """Change only the time input in copies of the omitted-key comparison reports."""
    assess=runpy.run_path(str(root/"check.py"))["assess"]
    upstream=runpy.run_path(str(root/"umbrella/read_umbrella.py"))
    require(Path(upstream["assess"].__code__.co_filename).resolve()==root/"check.py","evaluator path")
    rows=[]
    changes=Counter()
    for k in settings():
        if k[-1]!="ABSENT" or not k[0].startswith("R"):
            continue
        body=recs[k]["body"]
        first,last=test_bound(body,assess)
        for src,expected in ((body["derived_input"],first),(ablate(body["derived_input"]),last)):
            actual=upstream["hold_back"](upstream["assess"](src),body["keys"])
            require(actual==expected,("upstream comparison",k))
        row=dict(zip(LABELS,k))
        for prefix,item in [("omitted_",first),("without_bound_",last)]:
            for c in CLAIMS:
                row[prefix+c]=item[c]["status"]
                row[prefix+"findings_"+c]="|".join(item[c]["findings"])
        for fld in ("status","findings"):
            for c,change in zip(CLAIMS,delta(first,last,fld)):
                changes[fld+"_"+c]+=change
        if k[0]=="R5":
            require(first[CLAIMS[2]]["status"]=="CONTRADICTED" and
                    last[CLAIMS[2]]["status"]=="NOT_ESTABLISHED" and
                    "effect_not_orderable" in last[CLAIMS[2]]["findings"],k)
        require(last[CLAIMS[0]]["status"]==last[CLAIMS[2]]["status"]=="NOT_ESTABLISHED",k)
        require((last[CLAIMS[1]]["status"]=="ESTABLISHED")==(k[2]=="MATCH"),k)
        rows.append(row)
    require(len(rows)==45 and [changes["status_"+c] for c in CLAIMS]==[2,0,9],"dependency counts")
    return rows,dict(changes)


def inspect_samples(root,keys,recs):
    requests={(name,w):(root/folder,keys/(w+".txt") if w!="ABSENT" else None)
              for name,folder in folders.items() if name.startswith("R") for w in WITNESSES}
    obs=dict(zip(requests,observations(requests.values()),strict=True))
    records=[]
    counts=Counter()
    for (name,w),item in obs.items():
        kind=classify(item["witness"])
        require(kind==dict(zip(WITNESSES,("VERIFIED_PIN","NO_PIN","KEY_CONFLICT")))[w],(name,w))
        records.append(dict(fixture=name,witness_mode=w,classification=kind,observation=item))
        local=lambda o:{k:v for k,v in o.items() if k!="witness"}
        require(local(item)==local(obs[name,"SAMPLE"]),name)
        if w=="SAMPLE":
            counts["phone_receipts_checked"]+=item["phone_verified"]
            counts["statement_signatures_checked"]+=item["passkey_signatures"]
            counts["signed_heads_checked"]+=1
    diags=[]
    for k in settings():
        name,principal,phone,gate,w=k
        if not name.startswith("R"):
            continue
        outcome=recs[k]
        obs_item=obs[name,w]
        diag=diagnostic(outcome["exit"],outcome["body"].get("refused"),obs_item,principal,phone)
        require((diag is not None)==(outcome["exit"]==2),k)
        if diag is None:
            continue
        require(diag["exit"]==2 and diag["decision"]=="REFUSED" and
                not diag["trusted_witness_time"] and "result" not in diag,k)
        require((diag["phone_log"] is not None)==(phone=="MATCH"),k)
        require((diag["statement"] is not None)==(principal==phone=="MATCH"),k)
        counts["phone_observations"]+=int(diag["phone_log"] is not None)
        counts["statement_checks"]+=int(diag["statement"] is not None)
        counts["statements_bound_to_receipt"]+=int(diag["statement"]=="bound")
        counts["copies_with_disputed_row_4"]+=int(diag["witness"]["later_rows"]==[4])
        diags.append(dict(fixture=name,witness_mode=w,**diag))
    require(len(diags)==45 and [counts[x] for x in ("phone_receipts_checked","statement_signatures_checked",
            "signed_heads_checked","phone_observations","statement_checks","statements_bound_to_receipt",
            "copies_with_disputed_row_4")]==[40,4,5,15,5,2,9],"observation counts")
    return records,diags,dict(counts)


def run(root,initial=None):
    root=root.resolve()
    protocol=digest((HERE/"PROTOCOL.md").read_bytes())
    require(protocol=="ea392655b9b95f90dcfead89dc8f5af2213f154e7c7c6d92e68b43920abc6344","plan")
    pins=source_guard(root)
    with TemporaryDirectory() as tmp:
        keys=Path(tmp)
        public_keys=stage_keys(root,keys)
        recs=collect(root,keys) if initial is None else initial
        pairs=summarize_groups(recs)
        rows={k:extract(k,recs[k]) for k in settings()}
        prior=compare_prior(rows)
        dependencies,changes=dependency(root,recs)
        observed,diags,counters=inspect_samples(root,keys,recs)
        extra=controls(root,keys,keys/"copies")
    require(pins==source_guard(root),"checkout changed")
    reports=sum(row["exit"]==0 for row in rows.values())
    require((len(rows),reports,len(extra),sum(r["separate_diagnostic"] for r in extra))==(270,225,24,2),
            "totals")
    same_error=[r for r in extra if r["cli_refusal"]==REASON]
    qualified=sum(r["separate_diagnostic"] for r in same_error)
    require((len(same_error),qualified)==(10,2),"error ambiguity")
    summary=dict(commit=COMMIT,tree=TREE,protocol_sha256=protocol,
                 matrix=dict(trials=len(rows),reports=reports,refused=len(rows)-reports,**pairs),
                 prior_pr8_matches=prior,
                 dependency=dict(trials=len(dependencies),upstream_comparisons=2*len(dependencies),changes=changes),
                 separate_diagnostics=dict(trials=len(diags),**counters),
                 controls=dict(trials=len(extra),diagnostic=sum(r["separate_diagnostic"] for r in extra),
                               refusals=sum(r["exit"]==2 for r in extra),
                               identical_signature_errors=len(same_error),qualified_of_identical=qualified,
                               classifications=dict(Counter(r["classification"] for r in extra))))
    return {"matrix.csv":as_csv(list(rows.values())),"dependence.csv":as_csv(dependencies),
            "observations.json":as_json(observed),"diagnostics.json":as_json(diags),
            "controls.json":as_json(extra),"summary.json":as_json(summary),
            "provenance.json":as_json(dict(source_files_sha256=pins,decoded_keys_sha256=public_keys))}


def verify_manifest():
    entries=(HERE/"SHA256SUMS").read_bytes().decode("utf-8").splitlines()
    require(entries,"empty manifest")
    seen=set()
    for line in entries:
        expected,name=line.split("  ",1)
        path=(HERE/name).resolve()
        require(HERE in path.parents and path not in seen and len(expected)==64,name)
        require(digest(path.read_bytes())==expected,"file differs: "+name)
        seen.add(path)
    return len(seen)


def main():
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python -B replay.py <path-to-pinned-checkout>")
    root=Path(sys.argv[1]).resolve()
    print(verify_manifest(),"package files match the included SHA-256 list",flush=True)
    source_guard(root)
    subprocess.run([sys.executable,"-B","-X","utf8","-m","unittest","discover"],cwd=HERE,check=True)
    subprocess.run(["node",str(HERE/"test-observations.mjs"),str(root)],cwd=HERE,check=True)
    print("Running 270 fixed-folder requests and 24 copy controls",flush=True)
    outputs=run(root)
    require(set(outputs)=={p.name for p in (HERE/"results").iterdir()},"result inventory differs")
    diff=[n for n,v in outputs.items() if (HERE/"results"/n).read_bytes()!=v]
    require(not diff,"replay differed in "+", ".join(diff))
    print("Matched all",len(outputs),"result files byte for byte. No source or reference files written.")


if __name__=="__main__":
    main()
