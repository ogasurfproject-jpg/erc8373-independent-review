"""Derive three comparison surfaces from three previously verified public outputs."""
from pathlib import Path
from collections import Counter
from itertools import combinations
import hashlib, json, sys, importlib.util

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
PINS={'independent.json':'c0f8e0f40fc2ae909e9b06bb08093dc84f06832360f419fb9e7e0c47e1f6c289',
      'local-extended.json':'549ab40886d467b125d11efaf9034bbb1198a9efa21fc04550e39a7637054362',
      'orders.json':'74abdcfd9d7edce3f12f53d51b43085f582db214cfd66a82b9fa1df4854859a8'}
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
def fmt(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode('ascii')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(name):
    b=(DATA/name).read_bytes()
    need(sha(b)==PINS[name],name)
    return json.loads(b)
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def derive():
    prior=read('independent.json')
    runs=read('local-extended.json')['results']
    lookup=read('orders.json')['references']
    need(enc(prior['node'])==enc(prior['python']) and len(prior['python'])==32,'earlier independent comparisons')
    codes=['S','A','D','SS','AA','DD','SA','AS','SD','DS','AD','DA']
    subject=lookup['call']
    roles={'accept':'CALLER_ACCEPTED','dispute':'CALLER_DISPUTED','noticed':'PROVIDER_SAW_STOP'}
    rows={}
    for key in codes:
        report=prior['python'][key]['reading']
        refs=report['references']
        need(refs==sorted(set(refs)) and set(refs)<=set(lookup.values()),key)
        need(set(refs)==set().union(*(prior['node'][c]['reading']['references'] for c in key)),key+' union')
        summary=None
        for reader,row in runs[key].items():
            need(row['exit']==0 and not row['stderr'],key+' release')
            x=json.loads(row['stdout'])
            if summary is not None:need(enc(x)==enc(summary),key+' parity')
            summary=x
            need(x['signatures']==len(refs) and x['outcome']==report['outcome'] and
                 x['signaturesVerified'] is True and x['authorization']=='none' and
                 x['executionStopped'] is None and x['costStopped'] is None,'boundary')
        events=sorted(roles[n] for n in roles if lookup[n] in refs)
        need(set(events)==set({'S':'PROVIDER_SAW_STOP','A':'CALLER_ACCEPTED','D':'CALLER_DISPUTED'}[c] for c in key),'terminal labels')
        # The signed call is an external comparison anchor. The stop-only files lack it.
        call=subject if subject in refs else None
        need((call is None)==(key in ('S','SS')),'signed call coverage')
        exact={'profile':'agent-link.references.v1','signed_call_ref':call,'signed_payload_refs':refs}
        typed={'profile':'agent-link.statements.v1','signed_call_ref':call,'terminal_observations':events}
        rows[key]={'summary':summary,'references':exact,'statements':typed}
    invalid=[]
    for k in sorted(set(runs)-set(codes)):
        need(prior['python'][k]['reading'] is None and all(row['exit']==1 and not row['stdout'] for row in runs[k].values()),k)
        invalid.append(k)
    need(len(invalid)==20,'exclusions')
    pairs=[]
    for a,b in combinations(codes,2):
        equal={k:enc(rows[a][k])==enc(rows[b][k]) for k in rows[a]}
        byte_match={lang:runs[a][lang]['stdout']==runs[b][lang]['stdout'] for lang in ('node','python')}
        need(all(m==equal['summary'] for m in byte_match.values()),'serialization')
        # Independent fixture oracle deliberately uses the input symbols only.
        need(equal['references']==equal['statements']==(set(a)==set(b)),'case names')
        pairs.append({'a':a,'b':b,'same':equal,'stdout_equal':byte_match})
    need(len(pairs)==66,'pair count')
    return {'rows':rows,'pairs':pairs,'excluded':invalid,'job':subject}

def run_prf(m):
    target='prf/tools/relation_discrimination.py'
    pin=json.loads((DATA/'tool-pins.json').read_bytes())[target]
    script=ROOT/'tools'/target
    need(sha(script.read_bytes())==pin['sha256'],'PRF source')
    prf=module('pinned_prf',script)
    scope='supplied-export-set/'+m['job']
    policy=dict(kind='edge-relation',identity_policy='anchored',identity_aliases={},
        relation_type_policy='typed-exact',relation_type_aliases={},multiplicity_policy='set-collapsed',
        direction_policy='directed-exact',scope_policy='local-bounded',scope_anchor=scope)
    def state(k,axis):
        row=m['rows'][k]
        if axis=='references':
            edges=[('CARRIES_SIGNED_REFERENCE',d) for d in row[axis]['signed_payload_refs']]
        elif axis=='statements':
            edges=[(e,'provider' if e.startswith('PROVIDER') else 'caller') for e in row[axis]['terminal_observations']]
        else:
            edges=[('RETURNS_REPORT',enc(row[axis]).decode('ascii'))]
        return {'complete_scopes':[scope],'relations':[dict(source=m['job'],relation_type=r,target=t,scope=scope) for r,t in edges]}
    out=[]
    for pair in m['pairs']:
        a,b=pair['a'],pair['b']
        for axis,same in pair['same'].items():
            answer=prf.evaluate_relation(policy,state(a,axis),state(b,axis))
            need(answer['outcome']==('PRESERVED' if same else 'VIOLATED'),(a,b,axis))
            out.append(dict(a=a,b=b,axis=axis,**answer))
    left=state('SA','statements')
    right=state('SD','statements')
    incomplete=prf.evaluate_relation(policy,left,{'complete_scopes':[],'relations':[]})
    ignore=prf.evaluate_relation({**policy,'relation_type_policy':'type-ignored'},left,right)
    need(incomplete['outcome']=='UNVERIFIABLE' and ignore['outcome']=='PRESERVED','controls')
    return dict(policy=policy,results=out,missing_scope=incomplete,ignore_event_type=ignore)

if __name__=='__main__':
    m=derive()
    p=run_prf(m)
    for name,obj in [('cases',m),('prf',p)]:
        path=ROOT/'results'/(name+'.json')
        if '--save' in sys.argv:path.write_bytes(fmt(obj))
        else:need(path.read_bytes()==fmt(obj),name)
    print('PRF',dict(Counter(x['outcome'] for x in p['results'])))
    print('Same report with distinct event types',[(x['a'],x['b'])for x in m['pairs'] if x['same']['summary'] and not x['same']['statements']])
