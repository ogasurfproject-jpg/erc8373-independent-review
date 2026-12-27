"""Compare existing ERC-8183 records with a restricted observer. No calls or network."""
import csv
from collections import Counter, defaultdict
import gzip, hashlib, io, json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
MODES=('window','untilSettlement')
PINS={
    'logs.json.gz':'86b7bb296d0ee0f71ab5026718b6a191ff6995f9049a73a40a59cadd11c10de0',
    'evm.json':'b7f340febad9aea9a39cd46c989d90984b754c31953db11037f3ba218cc8b17a',
    'orders.json':'6e872d43261a3b66f0c2903c215756be68e7cec4f1a9bafb8e606efa0f3258fb'}
VOTE='0x3ac6bbab9dcbf72fe9811542635d49a34d7f8e76c9e1c12f0680494513f02c13'
END={'COMPLETE':('C',3),'REJECT':('R',4),'REFUND':('F',5)}

def check(ok,why):
    if not ok:
        raise ValueError(why)

def compact(data):
    return (json.dumps(data,sort_keys=True,separators=(',',':'))+'\n').encode()

def pretty(data):
    return (json.dumps(data,sort_keys=True,indent=2)+'\n').encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load():
    def read(n):
        b=(ROOT/'inputs'/n).read_bytes()
        check(digest(b)==PINS[n],n+' changed')
        return json.loads(gzip.decompress(b) if n.endswith('.gz') else b)
    records=read('logs.json.gz')
    schedules=read('evm.json')
    other=read('orders.json')
    check(len(schedules)==72 and len(other)==244 and not schedules.keys()&other.keys(),'call coverage')
    schedules.update(other)
    selected={}
    for key,group in records.items():
        variant,policy,rule=key.split('/')
        if variant!='instrumented':
            continue
        check(group['anchor']['instrumented'] and policy in MODES,'policy')
        for case,r in group['records'].items():
            if case in ('X1','X2','X3'):
                continue
            k=case+'/'+policy
            check(k not in selected,'duplicate '+k)
            selected[k]=dict(r,anchor=group['anchor'],runtime=group['runtimeKeccak256'])
    check(selected.keys()==schedules.keys() and len(selected)==316,'trace coverage')
    return selected,schedules

def per_policy(records,p):
    return {k.split('/')[0]:r for k,r in records.items() if k.endswith('/'+p)}

def observable(r,with_balances):
    # No case, call schedule, block/tick map, outcome or transaction counts in the key.
    values=[r['anchor'],r['runtime'],r['logs']]
    if with_balances:
        values.append(r['balances'])
    return compact(values)

def partitions(items,with_balances):
    groups=defaultdict(list)
    for case,r in items.items():
        groups[observable(r,with_balances)].append(case)
    return list(groups.values())

def revised_vote(rec):
    # Find an acceptance in the revised scope. Do not treat it as settlement.
    a=rec['anchor']
    votes=[log for log in rec['logs'] if log['address']==a['evaluator'] and
           log['topics'][:2]==[VOTE,a['revision']]]
    check(len(votes)<=1,'multiple revised acceptances')
    if not votes:
        return None
    value=int(votes[0]['data'],16)
    check(value in (0,1),'non-Boolean vote')
    return bool(value)

def decisions(rows):
    """Apply the pinned settle() priority to the state immediately before each call."""
    result=[]
    for len_history,(prev,cur) in enumerate(zip(rows,rows[1:]),start=1):
        tick,op,actual=cur[:3]
        if op!='S':
            continue
        actor,at,old_conflict,revision_conflict,status=prev[3:8]
        conflict=old_conflict if actor=='-' else revision_conflict
        if status!=2:
            predicted='TERMINAL'
        elif conflict:
            predicted='VOID'
        elif not at:
            predicted='NO_VERDICT'
        elif tick<at+5:
            predicted='WAIT'
        elif tick>=100:
            predicted='EXPIRED'
        else:
            # Recover the direction of the last accepted vote from the frozen call history.
            scope_is_original=actor=='-'
            accepted=[r[1] for r in rows[:len_history] if r[2]=='ACCEPT' and (r[1][1]=='0')==scope_is_original]
            check(len(accepted)==1,'decision scope')
            predicted='COMPLETE' if accepted[0].startswith('Y') else 'REJECT'
        check(actual==predicted, f'at {tick} expected {predicted} from pre-state, saw {actual}')
        result.append((tick,predicted))
    check(len(result)==sum(r[1]=='S' for r in rows) and bool(result),'settlement coverage')
    return result

def rank(case):
    return (case[0],int(case[1:]))

def summarize(items,balances):
    bins=partitions(items,balances)
    result={'distinctInputs':len(bins),'ambiguousTerminalKinds':[], 'oneKindDifferentTicks':[]}
    for group in bins:
        outcomes={items[k]['outcome'] for k in group}
        if len(outcomes)<2:
            continue
        row={k:items[k]['outcome'] for k in sorted(group,key=rank)}
        if len({x[0] for x in outcomes})>1:
            result['ambiguousTerminalKinds'].append(row)
        else:
            result['oneKindDifferentTicks'].append(row)
    return result

def compute():
    selected,records=load()
    report={}
    summary=io.StringIO()
    csvout=csv.writer(summary,lineterminator='\n')
    csvout.writerow('policy case evaluatorLogsSHA256 logCount revisedAnswer settlementCalls coreOutcome client provider escrow'.split())
    pairs={}
    for p in MODES:
        items=per_policy(selected,p)
        check(len(items)==158,'wrong case count')
        statuses=Counter()
        transitions=Counter()
        for case in sorted(items,key=rank):
            rec=items[case]
            trace=records[case+'/'+p]
            vote=revised_vote(rec)
            accepted=[x[1][0]=='Y' for x in trace if x[2]=='ACCEPT' and x[1][1]!='0']
            check(accepted==([] if vote is None else [vote]),case+' accepted answer')
            settled=decisions(trace)
            statuses.update(d for t,d in settled)
            terminal=[row for row in trace if row[2] in END]
            check(len(terminal)==1,case+' terminal count')
            row=terminal[0]
            kind,status=END[row[2]]
            check(rec['outcome']==kind+str(row[0]),case+' label')
            check(row[7]==trace[-1][7]==status,case+' status')
            check(row[8:]==trace[-1][8:]==rec['balances'],case+' balance')
            transitions[kind]+=1
            csvout.writerow([p,case,digest(compact(rec['logs'])),len(rec['logs']),
                'none' if vote is None else ('Yes' if vote else 'No'),
                ' '.join(str(t)+'='+d for t,d in settled),rec['outcome'],*rec['balances']])
        report[p]=dict(cases=len(items),settleChecks=sum(statuses.values()),settleReturns=statuses,
            terminalCounts=transitions,evaluatorOnly=summarize(items,False),
            withFinalBalances=summarize(items,True))
        pairs[p]={}
        for a,b in [('H17','H18'),('H4','H13'),('H5','H14'),('H32','H33'),
                    ('H12','H4'),('H4','H36'),('H12','H32')]:
            left,right=items[a],items[b]
            pair={case:dict(terminal=items[case]['outcome'],balances=items[case]['balances'],
                      roundVote=revised_vote(items[case]),callsFrom94=[x for x in records[case+'/'+p] if x[0]>=94])
                      for case in [a,b]}
            pair.update(sameEvaluatorInput=observable(left,False)==observable(right,False),
                        sameFinalBalances=left['balances']==right['balances'])
            pairs[p][a+'-'+b]=pair
    return {'summary.json':pretty(report),'pairs.json':pretty(pairs),'findings.csv':summary.getvalue().encode()}

def main():
    generated=compute()
    for name,data in generated.items():
        check((ROOT/'results'/name).read_bytes()==data,'saved file differs: '+name)
    for p,r in json.loads(generated['summary.json']).items():
        print(p,r['cases'],'cases,',r['settleChecks'],'settle calls,',
              r['withFinalBalances']['distinctInputs'],'distinct inputs with balances')
        print('Unresolved terminal kinds:',r['withFinalBalances']['ambiguousTerminalKinds'])
    print('PASS. Saved evidence only. No EVM execution.')

if __name__=='__main__':
    main()
