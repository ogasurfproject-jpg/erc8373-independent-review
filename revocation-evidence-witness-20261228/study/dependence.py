"""Dependency test on derived inputs. This never reruns a refused input as trusted."""
from copy import deepcopy
from matrix import CLAIMS,require


def statuses(obj):
    return tuple(obj[k]["status"] for k in CLAIMS)


def ablate(item):
    require(item["revocation"].get("time_witnessed") is True,"time bound required")
    out=deepcopy(item)
    r=out["revocation"]
    r["time_witnessed"]=False
    del r["witnessed_at"]
    return out


def projection(base,keys):
    """Apply the published phone, gate and principal key conditions to abstract findings."""
    out=deepcopy(base)
    for name,roles in zip(CLAIMS,(("principal","phone"),("phone","gate"),("phone",))):
        for role in roles:
            if role=="gate" and role not in keys:
                continue
            state=keys[role]
            require(state in ("match","conflict","not supplied"),"unknown state")
            if state!="match":
                if out[name]["status"]=="ESTABLISHED":
                    out[name]["status"]="NOT_ESTABLISHED"
                why="conflict" if state=="conflict" else "not_supplied"
                out[name]["findings"].append(role+"_key_"+why)
    return out


def test_bound(case,assess):
    before=case["derived_input"]
    require(not before["sink"]["head"]["signed"],"requires an omitted-key control")
    raw=assess(deepcopy(before))
    first=projection(raw,case["keys"])
    require(first==case["result"],"reconstruction before removing time")
    altered=ablate(before)
    latter=projection(assess(altered),case["keys"])
    require(first[CLAIMS[1]]==latter[CLAIMS[1]],"claim 2 changed")
    return first,latter
