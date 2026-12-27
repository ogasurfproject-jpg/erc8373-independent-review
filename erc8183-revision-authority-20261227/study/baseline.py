"""Independent reading of the baseline arm in ThoughtProof Foundry-03."""
import csv
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

PIN='e9d144f30c7faa01753043cccef6d12326ef7fff932f92f3f93c76471a921f13'
PREFIX='TP8183-B01T-Foundry-03-G5-G6-Review/'
STATE={3:'Completed',4:'Rejected',5:'Expired'}
CODE={3:'C',4:'R',5:'F'}

def check(value, context):
    if not value:
        raise ValueError(context)

def predict(job):
    """Derive the first terminal code from just the policy and ordered stimuli."""
    policy=job['policy']
    check(policy in ('immediate','window','untilSettlement'), 'unknown baseline policy')
    first=None
    blocked=False
    for t,event in job['events']:
        if event in ('YES','NO'):
            if first is None and t<=90:
                first=(t,event)
                if policy=='immediate':
                    return ('C' if event=='YES' else 'R')+str(t)
            elif first and event!=first[1] and (policy=='untilSettlement' or t<first[0]+5):
                blocked=True
        elif event=='SETTLE':
            if first and not blocked and first[0]+5<=t<100:
                return ('C' if first[1]=='YES' else 'R')+str(t)
        elif event=='CLAIM' and t>=100:
            return 'F'+str(t)
        else:
            check(event in ('PRIMARY_CONFLICT','EXPIRY_CHECK'),event)
    raise ValueError(job['id'])

def digest(data):
    return sha256(data).hexdigest()

def validate(z):
    manifest=z.read(PREFIX+'SHA256SUMS')
    check(digest(manifest)=='a979584e6990f4b700a2f9ca3645407753c03e96eb5759d5159097252abdb542','manifest pin')
    files={name:h for h,name in (line.split('  ',1) for line in manifest.decode().splitlines())}
    check(len(files)==1123 and len(z.namelist())==1124,'manifest count')
    for name,h in files.items():
        check(digest(z.read(PREFIX+name))==h,name)

def prep(archive,folder):
    check(digest(archive.read_bytes())==PIN, 'Unexpected Foundry-03 archive')
    with ZipFile(archive) as z:
        validate(z)
        prefix=PREFIX+'projects/baseline/'
        for member in z.namelist():
            if not member.startswith(prefix):
                continue
            rel=PurePosixPath(member[len(prefix):])
            if rel.name!='LICENSE' and rel.suffix!='.sol' and str(rel)!='foundry.toml':
                continue
            check(not rel.is_absolute() and '..' not in rel.parts and '\\' not in member,member)
            target=folder/rel
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(z.read(member))
    (folder/'raw').mkdir()

def analyse(archive,raw):
    check(digest(archive.read_bytes())==PIN,'archive changed')
    with ZipFile(archive) as z:
        jobs=[j for j in json.loads(z.read(PREFIX+'plan/inputs.json'))['jobs'] if j['id'].startswith('baseline/')]
        check(len(jobs)==72 and len({j['id'] for j in jobs})==72,'baseline plan')
        predictions={j['id']:predict(j) for j in jobs}
        ref={r['id']:r for r in csv.DictReader(z.read(PREFIX+'reference/expected.csv').decode().splitlines())}
        check(len(list(raw.glob('job_*.jsonl')))==72,'local raw count')
        out=[]
        for job in jobs:
            name=job['id']
            idx=job['planIdx']
            filename='job_%03d.jsonl'%idx
            data=(raw/filename).read_bytes()
            meta,*steps=[json.loads(s) for s in data.splitlines()]
            check(meta['record']=='meta' and meta['id']==name and meta['planIdx']==idx and
                  meta['policy']==job['policy'] and meta['guardMode']=='both',name+' meta')
            check(meta['setup']=={'transitions':['Open','Funded','Submitted'],'submitLogVerified':True,
                                  'preBalances':[0,0,100],'totalSupply':100},name+' setup')
            check([[s['tick'],s['event']] for s in steps]==job['events'],name+' schedule')
            status,balances,code=2,[0,0,100],None
            for i,s in enumerate(steps):
                check(s['record']=='step' and s['i']==i and s['timestamp']==meta['t0']+s['tick'], name+' index')
                check(s['beforeStatus']==status and s['beforeBalances']==balances, name+' continuity')
                status=s['afterStatus']
                if status!=s['beforeStatus']:
                    check(code is None and status in STATE,name+' one terminal')
                    code=CODE[status]+str(s['tick'])
                balances={2:[0,0,100],3:[0,100,0],4:[100,0,0],5:[100,0,0]}[status]
                check(s['afterBalances']==balances and s['totalSupply']==100 and not any(s['otherBalances']),name+' money')
            r=ref[name]
            check(code==predictions[name]==r['expected'] and r['expectedState']==STATE[status] and
                  int(r['planIdx'])==idx and balances==[int(r['expected'+a]) for a in ['Client','Provider','Core']],name+' outcome')
            for run in ['run-1','run-2']:
                check(data==z.read(PREFIX+run+'/baseline/raw/'+filename),name+' '+run+' raw bytes')
            out.append({'id':name,'planIdx':idx,'outcome':code,'steps':len(steps),
                        'balances':balances,'localEqualsBoth':True,'jsonlSHA256':digest(data)})
    return out
