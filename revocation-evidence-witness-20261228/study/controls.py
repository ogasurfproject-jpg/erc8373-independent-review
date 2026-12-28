"""Local copies only. No synthetic private keys and no signing."""
from pathlib import Path
import json
import shutil
import subprocess
from matrix import HERE,folders,options,invoke,require
from diagnostics import classify,diagnostic

# ID, source of pin, expected exit, classification, diagnostic permitted?
PLANS = [
    ("original","SAMPLE",0,"VERIFIED_PIN",False),
    ("omitted","ABSENT",0,"NO_PIN",False),
    ("alternate","OTHER",2,"KEY_CONFLICT",True),
    ("no_bundle_match","SAMPLE",0,"VERIFIED_PIN",False),
    ("no_bundle_other","OTHER",2,"UNRESOLVED",False),
    ("different_signature_match","SAMPLE",2,"UNRESOLVED",False),
    ("different_signature_other","OTHER",2,"UNRESOLVED",False),
    ("other_snapshot_match","SAMPLE",2,"SNAPSHOT_MISMATCH",False),
    ("other_snapshot_other","OTHER",2,"SNAPSHOT_MISMATCH",False),
    ("wrong_key_format","OTHER",2,"MALFORMED_PIN",False),
    ("head_absent_key_present","OTHER",2,"NO_SIGNED_HEAD",False),
    ("bundle_disagrees_but_pin_verifies","SAMPLE",0,"VERIFIED_PIN",False),
]


def observations(requests):
    entries=[dict(folder=str(p),pin=f.read_text(encoding="ascii").strip() if f else None) for p,f in requests]
    data=subprocess.check_output(["node",str(HERE/"observe.mjs")],input=json.dumps(entries).encode(),timeout=60)
    return json.loads(data)


def controls(root,keys,work):
    result=[]
    for id in ("R0","R5"):
        for mode,want_pin,expected,category,show in PLANS:
            location=work/id/mode
            exclude=()
            if mode.startswith("no_bundle"):
                exclude=("witness-public-key.txt",)
            if mode=="head_absent_key_present":
                exclude=("witness-head.json",)
            shutil.copytree(root/folders[id],location,ignore=shutil.ignore_patterns(*exclude))
            external=options(keys,(id,"MATCH","MATCH","N/A",want_pin))
            head=location/"witness-head.json"
            control=root/folders["R1"]/"witness-head.json"
            if mode.startswith("different_signature"):
                # Valid public signature for a different body, paired in a temporary copy.
                body=json.loads(head.read_bytes())
                body["sig"]=json.loads(control.read_bytes())["sig"]
                head.write_bytes((json.dumps(body,separators=(",",":"))+"\n").encode())
            elif mode.startswith("other_snapshot"):
                shutil.copyfile(control,head)
            elif mode=="wrong_key_format":
                external["witness"]=keys/"R0-principal.txt"
            elif mode=="bundle_disagrees_but_pin_verifies":
                shutil.copyfile(keys/"OTHER.txt",location/"witness-public-key.txt")
            observation=observations([(location,external.get("witness"))])[0]
            trial=invoke(root,location,external)
            failure=trial["body"].get("refused")
            label=classify(observation["witness"])
            diag=diagnostic(trial["exit"],failure,observation,"MATCH","MATCH")
            require((trial["exit"],label,diag is not None)==(expected,category,show),
                    (id,mode,trial["exit"],failure,label,diag))
            result.append(dict(fixture=id,control=mode,exit=trial["exit"],cli_refusal=failure,
                               observation=observation["witness"],classification=label,
                               separate_diagnostic=diag is not None))
    return result
