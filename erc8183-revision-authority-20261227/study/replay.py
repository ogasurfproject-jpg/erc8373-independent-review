"""Offline, read-only replay of a proposed single-revision policy for ERC-8183."""
import sys
sys.dont_write_bytecode=True
import argparse
from collections import Counter
import csv
from io import StringIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import baseline
from baseline import check, digest
import generate
import model
import orders
import test_model
import test_orders

D0='tp8183-b01t-deliverable-v0.4'
D1='tp8183-b01t-deliverable-v0.5'
STATES={2:'Submitted',3:'Completed',4:'Rejected',5:'Expired'}

def canonical(data):
    return json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()

def pretty(data):
    return (json.dumps(data,ensure_ascii=True,indent=2,sort_keys=True)+'\n').encode()

def integrity(root):
    entries={}
    for line in (root/'SHA256SUMS').read_text(encoding='ascii').splitlines():
        h,name=line.split('  ',1)
        check(re.fullmatch(r'[0-9a-f]{64}',h) and name not in entries and
              (root/name).resolve().is_relative_to(root), 'invalid manifest '+name)
        entries[name]=h
        check(digest((root/name).read_bytes())==h,'file changed '+name)
    check(entries['cases.txt']=='fa46ddede58a41c5731d596418cb69587c1847d390bf2e9040b98be9af6e60f1','main schedule')
    check(entries['vendor/erc8183-reference/contracts/ACPCore.sol']=='e9d077e112addd07c1adab8807c9541399cfb459e9790e37c87b7ee8da7b977d','core pin')
    print('Validated', len(entries), 'file digests.')

def observed(folder):
    traces={}
    for f in sorted(folder.glob('*.csv')):
        name=f.stem.replace('_','/')
        rows=[]
        for line in f.read_text(encoding='ascii').splitlines():
            t,cmd,reason,who,*ns=line.split(',')
            check(len(ns)==7 and 0<int(cmd)<len(generate.NAMES),'bad step '+name)
            rows.append([int(t),generate.NAMES[int(cmd)],reason,who,*map(int,ns)])
        check(name not in traces,'duplicate trace '+name)
        traces[name]=rows
    return traces

def result(rows):
    terminal=[r for r in rows if r[2] in ('COMPLETE','REJECT','REFUND')]
    check(len(terminal)==1,'one terminal action required')
    r=terminal[0]
    return {3:'C',4:'R',5:'F'}[r[7]]+str(r[0])

def comparison(matrix,recorded,extra=False):
    check(recorded.keys()==matrix.keys(),'missing or extra trace')
    supplemental=dict(orders.schedules())
    forecasts={x[0]:x for x in model.definitions()}
    for k,v in matrix.items():
        key,policy=k.split('/')
        rows=recorded[k]
        expected_steps=v['steps']
        check(len(rows)==len(expected_steps),k+' step count')
        for i,(a,b) in enumerate(zip(rows,expected_steps)):
            check(a==b,f'{k} row {i+1} EVM {a} Python {b}')
        pair=(rows[-1][3],result(rows))
        check(pair==(v['appointment'],v['outcome']),k+' outcome')
        if extra:
            check(pair==orders.classify(supplemental[key]),k+' partial order')
        else:
            r=forecasts[key]
            check(pair==(r[3],r[4 if policy=='window' else 5]),k+' forecast')
    count=sum(map(len,recorded.values()))
    check(count==(2444 if extra else 692),'total steps')
    return count

def readback_controls(matrix,records):
    """Only in-memory copies change. A mismatch must stop the comparison."""
    from copy import deepcopy
    for action in ['reorder','balance','missing_step','wrong_trace','missing_trace']:
        altered=deepcopy(records)
        sample=altered['H18/window']
        if action=='reorder':
            sample[5],sample[6]=sample[6],sample[5]
        elif action=='balance':
            sample[-1][8]=0
        elif action=='missing_step':
            sample.pop(5)
        elif action=='wrong_trace':
            altered['H18/window']=altered['H17/window']
        else:
            del altered['H18/window']
        try:
            comparison(matrix,altered)
        except ValueError:
            continue
        raise ValueError('Missed control '+action)
    print('Five altered readbacks detected.')

def tabulate(records,extra=False):
    stream=StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['case','policy','return_rule','stimuli','revised_actor','outcome','state',
                     'client','provider','escrow','original_conflict','new_conflict','steps','trace_sha256'])
    rows=([(k,'allow',s) for k,s in orders.schedules()] if extra else
          [(k,r,s) for k,r,s,*_ in model.definitions()])
    for k,rule,schedule in rows:
        for policy in ['window','untilSettlement']:
            t=records[k+'/'+policy]
            last=t[-1]
            writer.writerow([k,policy,rule,schedule,last[3],result(t),STATES[last[7]],*last[8:],
                             *last[5:7],len(t),digest(canonical(t))])
    return stream.getvalue().encode('ascii')

def statistics(records,more):
    stats={}
    for mode in ['window','untilSettlement']:
        selector='/'+mode
        group=[(t[-1][3],result(t)) for k,t in more.items() if k.startswith('P') and k.endswith(selector)]
        check(Counter(group)=={('A','C97'):4,('A','F101'):16,('D','F101'):100},selector+' orders')
        main=Counter(result(t) for k,t in records.items() if k.endswith(selector))
        stats[mode]={'mainOutcomes':dict(main),'permutations':[
            {'actor':a,'result':b,'count':n} for (a,b),n in sorted(Counter(group).items())],
            'freshVote90':result(more['T1'+selector]),'freshVote91':result(more['T2'+selector])}
    stats['differentPolicyOutcomes']=[k for k,*_ in model.definitions()
        if result(records[k+'/window'])!=result(records[k+'/untilSettlement'])]
    check(stats['differentPolicyOutcomes']==['H19','H29','H33'],'changed policy comparison')
    return stats

def evidence(records,more):
    return {'evm.json':canonical(records)+b'\n', 'orders.json':canonical(more)+b'\n',
            'matrix.csv':tabulate(records), 'orders.csv':tabulate(more,True),
            'summary.json':pretty(statistics(records,more))}

def safe_env():
    keys={'SYSTEMROOT','WINDIR','COMSPEC','USERPROFILE','HOME','TEMP','TMP','LOCALAPPDATA',
          'PATH','PATHEXT','APPDATA','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','PROGRAMFILES',
          'LANG','LC_ALL','TMPDIR'}
    ev={k:v for k,v in os.environ.items() if k.upper() in keys}
    ev.update(FOUNDRY_OFFLINE='true',FOUNDRY_FFI='false',RAYON_NUM_THREADS='3',NO_COLOR='1',
              PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    return ev

def rvr(matrix,records):
    data=canonical(dict(expected={k:v['steps'] for k,v in matrix.items()},observed=records,original=D0,revised=D1))
    proc=subprocess.run(['node',str(ROOT/'verify.mjs')],input=data,capture_output=True,
                        cwd=ROOT,env=safe_env(),timeout=160)
    check(proc.returncode==0,proc.stderr.decode(errors='replace')[:1500])
    material=json.loads(proc.stdout)
    check(len(material['checks'])==7,'ReceiptOS total')
    return pretty(material)

def run_forge(where,solc,expected,new=False):
    forge=shutil.which('forge') or Path.home()/'.foundry/bin'/('forge.exe' if os.name=='nt' else 'forge')
    proc=subprocess.run([str(forge),'test','--offline','--use',str(solc),'-j','3'],
                        cwd=where,env=safe_env(),capture_output=True,timeout=360)
    log=(proc.stdout+proc.stderr).decode('utf8','replace')
    check(proc.returncode==0 and log.count('[PASS]')==expected and '[FAIL' not in log,log[-2200:])
    if new:
        check(log.count('runs: 128')==2,'the two 128-case fuzz checks did not complete')
    print(where.name, expected, 'passed in Forge.')

def get_solc(arg):
    h=Path.home()
    candidates=[h/'AppData/Roaming/svm',h/'.svm',h/'.local/share/svm',h/'Library/Application Support/svm']
    names=[p/'0.8.24'/n for p in candidates for n in ('solc-0.8.24','solc-0.8.24.exe')]
    s=Path(arg).resolve() if arg else next((p for p in names if p.is_file()),shutil.which('solc'))
    check(s and Path(s).is_file(),'Pass --solc PATH_TO_SOLC_0.8.24')
    version=subprocess.check_output([str(s),'--version'],timeout=20,env=safe_env())
    check(b'0.8.24+commit.e11b9ed9' in version,'expected solc 0.8.24+commit.e11b9ed9')
    return s

def match_file(name,data):
    check((ROOT/'results'/name).read_bytes()==data,'saved result differs '+name)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solc',help='Path to native solc 0.8.24')
    parser.add_argument('--inspect',action='store_true',help='Check saved traces with Python only')
    parser.add_argument('--archive',type=Path,help='Also run the 72 upstream jobs from a pinned Foundry-03 ZIP')
    args=parser.parse_args()
    if args.inspect and args.archive:
        parser.error('--archive requires a full run')
    if not __debug__:
        parser.error('Do not use optimized mode')
    integrity(ROOT)
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in [test_model,test_orders])
    check(unittest.TextTestRunner().run(suite).wasSuccessful(),'model tests')
    a,b=model.matrix(),orders.matrix()
    with TemporaryDirectory(prefix='erc8183-') as tmp:
        if args.inspect:
            records=json.loads((ROOT/'results/evm.json').read_bytes())
            more=json.loads((ROOT/'results/orders.json').read_bytes())
        else:
            solc=get_solc(args.solc)
            if args.archive:
                upstream=Path(tmp)/'baseline'
                baseline.prep(args.archive,upstream)
                run_forge(upstream,solc,72)
                result_set=baseline.analyse(args.archive,upstream/'raw')
                match_file('baseline.json',pretty(result_set))
                print('All 72 local JSONL files match both upstream runs byte for byte.')
            casework=Path(tmp)/'extension'
            for d in ('src','test','vendor/erc8183-reference','vendor/openzeppelin-contracts'):
                shutil.copytree(ROOT/d,casework/d)
            shutil.copyfile(ROOT/'foundry.toml',casework/'foundry.toml')
            (casework/'raw').mkdir()
            generate.generate(casework)
            orders.render(casework)
            run_forge(casework,solc,319,new=True)
            combined=observed(casework/'raw')
            check(set(combined)==set(a)|set(b),'full matrix')
            records={k:combined[k] for k in a}
            more={k:combined[k] for k in b}
        n=comparison(a,records)
        m=comparison(b,more,True)
        readback_controls(a,records)
        for name,data in evidence(records,more).items():
            match_file(name,data)
        print(f'Main {len(records)} rows, {n} steps. Additional {len(more)} rows, {m} steps.')
        print('Per policy, 120 orders yield 4 completions, 16 appointments without an accepted vote, 100 without appointment.')
        if not args.inspect:
            match_file('receiptos.json',rvr(a,records))
            print('ReceiptOS Verify 7/7 reproduced, including two expected REFUTED controls.')
            if not args.archive:
                print('Optional upstream baseline was skipped. Use --archive to run it.')
        else:
            print('Inspect only. Saved traces matched Python. Forge, upstream and ReceiptOS were not run.')
    print('PASS')

if __name__=='__main__':
    main()
