"""Pinned RVR v0 digest judgments, self replay and replay against an earlier baseline."""
from pathlib import Path
import json,sys,base64
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import ROOT, DATA, derive, need, module, sha, enc, fmt
vf=Path(sys.argv[1]).resolve()
for name,digest in json.loads((DATA/'site.json').read_bytes())['selected_runtime_sources'].items():
    need(sha((vf/name).read_bytes())==digest,name)
bridge=module('bridge',vf/'src/adapters/native/rvr-bridge.py')
r=bridge.native
p=r.load_json(r.PROFILE_PATH)
schema=r.load_json(r.PACKAGE/'rvr.schema.json')
m=r.PROFILE_MANIFEST_SCHEMA_PATH.read_bytes()
pd,_,_=r.audit_profile(p,r.parse_json_bytes(m,'manifest schema'),m)
need(pd=='51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948','profile pin')
data=derive()
def candidate(value,expected,missing=False):
    return bridge.make_case(base64.b64encode(value).decode(),expected,missing)
def original(c):return r.make_bundle(c,p,pd,schema)
def score(bundle,c):
    res=r.recompute(bundle,c,pd,schema)
    return {k:res.get(k) for k in ('verificationOutcome','recomputationStatus','verificationReasonCode','reasonCode','canonicalResultDigest')}
rows=[]
for pair in data['pairs']:
    a,b=pair['a'],pair['b']
    for axis,same in pair['same'].items():
        old,new=[enc(data['rows'][k][axis]) for k in [a,b]]
        target=sha(old)
        observed=candidate(new,target)
        prior=candidate(old,target)
        fresh=score(original(observed),observed)
        prior_replay=score(original(prior),observed)
        want='VERIFIED' if same else 'REFUTED'
        need(fresh['verificationOutcome']==want and fresh['recomputationStatus']=='REPRODUCED',fresh)
        need(prior_replay['verificationOutcome']==want and prior_replay['recomputationStatus']==('REPRODUCED' if same else 'DIVERGED'),prior_replay)
        rows.append(dict(a=a,b=b,axis=axis,reference_sha256=target,observed_sha256=sha(new),
                         self_replay=fresh,against_baseline=prior_replay))
missing=candidate(b'',sha(enc(data['rows']['SA']['references'])),True)
unknown=score(original(missing),missing)
need(unknown['verificationOutcome']=='UNVERIFIABLE',unknown)
result={'profile_digest':pd,'rows':rows,'missing_evidence':unknown}
out=ROOT/'results'/'rvr.json'
if '--save' in sys.argv:out.write_bytes(fmt(result))
else:need(out.read_bytes()==fmt(result),'rvr.json')
print('RVR checks',len(rows)*2,'unknown control',unknown['recomputationStatus'])
