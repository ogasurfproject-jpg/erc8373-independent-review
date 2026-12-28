"""Score frozen observations without running or importing any upstream code."""
from pathlib import Path
import argparse
import hashlib
import json
import copy

HERE = Path(__file__).resolve().parent
R = HERE/'results'
ARCHIVE = 'b4bf5dd32da914ccc5ed2dded42aac41ae01b868414f7762a8eadadb502604a8'
PUBLISHED = {
    'ubuntu.json':'b3560e60339d9090e3caebb72ec7019acdabe1b9ccfaba1cf23f3b9557f073c1',
    'windows.json':'53f1150fc249d9bf85cb5d6f285c53ae6afb8dd09920b26434af5d7e4b5762cd'
}
FIRST = '1c8d1431f404f1f9ae983d75a7de3f6fca4dfc7332ed753d3c19435fe176705e'
FRESH = '65677e0e325ea17715163812fd618e8f599c7c87a54738c968c2428d0e3e2bcf'
EXTENDED = '549ab40886d467b125d11efaf9034bbb1198a9efa21fc04550e39a7637054362'
DIAG = {
    'node':'Stopped. Check the selected mode, protected folder, record and independent code. See the MCP guide.',
    'python':'No verdict. Use request_check.py ORIGINAL_CODE RECEIPT [SECOND_RECEIPT].'
}
KEY = {'accept':'A', 'stop':'S', 'dispute':'D', 'changed':'X'}
BASE = {k:v for k,v in KEY.items() if k!='changed'}
NAMES = {**BASE, **{a+'+'+b:BASE[a]+BASE[b] for a in BASE for b in BASE},
         'changed':'X','changed+accept':'XA','accept+changed':'AX',
         'wrong-anchor':'wrong-A','wrong-pair-anchor':'wrong-SA'}

def require(ok, name):
    if not ok:
        raise ValueError(str(name))

def unique(pairs):
    obj = dict(pairs)
    require(len(obj)==len(pairs),'repeated JSON member')
    return obj

def decode(s):
    return json.loads(s,object_pairs_hook=unique)

def canon(x):
    return json.dumps(x,allow_nan=False,sort_keys=True,separators=(',',':'))

def load(p, digest=None):
    b=p.read_bytes()
    require(len(b)<1024*1024 and (digest is None or hashlib.sha256(b).hexdigest()==digest),p)
    return decode(b)

def project(row):
    # 'distinct_records' in the local readings counts payload references.
    # The release calls that 'signatures'. It counts histories in 'distinctRecords'.
    r=row['reading']
    if r is None:
        require(row['exit']==1 and row['reason'] in ('signature','request_code'),row)
        return None
    require(row['exit']==0 and r['authorization']=='none' and r['inference']=='unchecked'
            and r['execution']==r['billing']=='unknown',r)
    require(r['distinct_records']==len(set(r['references'])),r)
    return {'scope':'desktop-request','state':'review_required' if r['review'] else 'verified',
        'signaturesVerified':r['signaturesVerified'],'verified':r['verified'],'outcome':r['outcome'],
        'signatures':len(r['references']),'codeMatched':True,'distinctRecords':2 if r['review'] else 1,
        'historyOnly':True,'inferenceChecked':False,'authorization':r['authorization'],
        'costStopped':None,'executionStopped':None}

def agrees(x, expected, reader, osname):
    if set(x)!={'exit','stderr','stdout'} or type(x['exit']) is not int:
        return False
    eol='\r\n' if osname=='Windows' and reader=='python' else '\n'
    if expected is None:
        return x['exit']==1 and x['stdout']=='' and x['stderr']==DIAG[reader]+eol
    s=x['stdout']
    if x['exit']!=0 or x['stderr']!='' or not s.endswith(eol):
        return False
    s=s[:-len(eol)]
    return '\r' not in s and '\n' not in s and canon(decode(s))==canon(expected)

def mismatches(data,names,ind):
    rows=data['results']
    require(set(rows)==set(names),'case ids')
    out=[]
    for k,i in names.items():
        require(set(rows[k])==set(DIAG),k)
        for reader in DIAG:
            if not agrees(rows[k][reader],project(ind[reader][i]),reader,data['environment']['os']):
                out.append(k+'/'+reader)
    return sorted(out)

def check_extended(data,ind):
    require(data['zip']==ARCHIVE,'archive')
    expected=load(R/'local-release-windows.json',FRESH)['inputs']
    require(data['readers']=={k:expected[k]['sha256'] for k in ('request_check.py','agent-link-mcp.mjs')},'reader bytes')
    names={s:s for s in ind['node']}
    failures=mismatches(data,names,ind)
    require(not failures and len(names)==32,failures)
    return dict(checked=64,matched=64,original=34,additional=30,failures=failures)

def controls(data,ind):
    out={}
    for mode in ['first','last','always_accept','both_grant']:
        tmp=copy.deepcopy(data)
        dst=tmp['results']
        for name in NAMES:
            if mode=='always_accept':
                dst[name]=data['results']['accept']
            elif mode=='both_grant' and name=='accept+stop':
                for item in dst[name].values():
                    s=item['stdout']
                    require('"authorization":"none"' in s,'control')
                    item['stdout']=s.replace('"authorization":"none"','"authorization":"execute"')
            elif mode in ['first','last'] and '+' in name:
                dst[name]=data['results'][name.split('+')[0 if mode=='first' else 1]]
        out[mode]=mismatches(tmp,NAMES,ind)
    require({k:len(v) for k,v in out.items()}==dict(first=14,last=14,always_accept=30,both_grant=2),out)
    return out

def check_base(data,ind):
    local=load(R/'local-release-windows.json',FRESH)
    for field in ('zip','inputs','capture','format'):
        require(canon(data[field])==canon(local[field]),field)
    require(data['zip']==ARCHIVE and data['format']=='AgentLink/request-lab/1','source pin')
    require(data['capture']=={'bytes':4636,'sha256':'a6dc8e04e44a329969378edab361751575119141a7145673bf5c1e376342aa22'},'capture')
    for k,h in ind['fixtures'].items():
        key=k if k=='changed.json' else 'request-cases/'+k
        require(data['inputs'][key]['sha256']==h,key)
    diffs=mismatches(data,NAMES,ind)
    require(not diffs,diffs)
    return {'environment':data['environment'],'matched':34,'checked':34,'failures':diffs,
            'deliberate_control_differences':controls(data,ind)}

def audit(retained=None):
    first=load(R/'FIRST.json',FIRST)
    for name,sha in first['files'].items():
        require(hashlib.sha256((HERE/name).read_bytes()).hexdigest()==sha,name)
    require(load(R/'SECOND.json')['sha256']==FRESH,'step 2')
    ind=load(R/'independent.json')
    require(canon(ind['python'])==canon(ind['node']) and len(ind['node'])==32,'local verdicts')
    base=load(R/'local-release-windows.json',FRESH)
    ext=load(R/'local-extended.json',EXTENDED)
    out={'fresh':check_base(base,ind),'extended':check_extended(ext,ind)}
    for name,short in NAMES.items():
        require(base['results'][name]==ext['results'][short],name)
    if retained is not None:
        for n,pin in PUBLISHED.items():
            out[n]=check_base(load(retained/n,pin),ind)
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--retained',type=Path,help='optional directory containing both original JSON captures')
    ap.add_argument('--save',type=Path)
    args=ap.parse_args()
    result=audit(args.retained)
    if args.save:
        with args.save.open('xb') as o:
            o.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    else:
        expected=load(R/'comparison.json')
        for key,item in result.items():
            require(canon(expected[key])==canon(item),key)
    for key,item in result.items():
        print(key,item['matched'],'of',item['checked'],'matched')
