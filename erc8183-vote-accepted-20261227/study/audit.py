"""Read each evaluator stream first. Compare the findings to the separate frozen call record."""
import csv, io, json
from collections import Counter
from build import check, sha
import reader

POLICIES=('untilSettlement','window')
TERMINAL={'COMPLETE':'C','REJECT':'R','REFUND':'F'}

def packed(data):
    return (json.dumps(data,sort_keys=True,separators=(',',':'))+'\n').encode()

def pretty(data):
    return (json.dumps(data,sort_keys=True,indent=2)+'\n').encode()

def pos(b):
    return '.'.join(map(str,b or []))

def role(a,who):
    return None if who is None else 'A' if who==a['original'] else 'B'

def signature(a,found):
    return [found['state'],role(a,found['reviewer']),found['answer']]

def prediction(rows):
    last=rows[-1]
    actor=last[3]
    votes=[r for r in rows if r[2]=='ACCEPT' and r[1][1]!='0']
    check(len(votes)<=1,'too many acceptances in the reference')
    if actor=='-':
        return ['NO_REVISION',None,None]
    if actor=='D':
        return ['NO_APPOINTMENT',None,None]
    if not votes:
        return ['APPOINTED_NO_ACCEPTANCE',actor,None]
    return ['ACCEPTED_THEN_CONFLICT' if last[6] else 'ACCEPTED',actor,votes[0][1][0]=='Y']

def check_calls(k,a,rec,answer,rows):
    # Derive block/transaction slots from the recorded schedule. E is a boundary observation.
    by_tick={}
    expected=[]
    gate={'admission':None,'appointment':None}
    for t,op,result,*_ in rows:
        tx=by_tick.setdefault(t,0)
        if op=='E':
            continue
        by_tick[t]+=1
        slot=[11+len(by_tick)-1,tx]
        if result=='ADMIT':
            gate['admission']=slot
        if result=='APPOINT':
            gate['appointment']=slot
        if result=='ACCEPT':
            scope=a['parent'] if op[1]=='0' else a['revision']
            reviewer=a['eligible'][-1] if op[1]=='B' else a['original']
            expected.append([*slot,scope,reviewer,op[0]=='Y'])
    check([[t,11+i,count] for i,(t,count) in enumerate(by_tick.items())]==rec['blocks'],k+' blocks')
    check(sum(by_tick.values())==rec['receipts'],k+' receipts')
    outcomes=[TERMINAL[r[2]]+str(r[0]) for r in rows if r[2] in TERMINAL]
    check(outcomes==[rec['outcome']] and rec['balances']==rows[-1][8:],k+' disposition or balance')
    if not a['instrumented']:
        check(answer['state']=='UNOBSERVABLE',k+' unsupported legacy event inference')
        check(not any(log['topics'][0]==reader.VOTE for log in rec['logs']),k+' legacy vote event')
        return []
    observed=[]
    for log in rec['logs']:
        if log['topics'][0]==reader.VOTE:
            observed.append([*reader.position(log)[:2],log['topics'][1],
                reader.indexed_address(log['topics'][2]),bool(int(log['data'],16))])
    check(expected==observed,k+' wrong acceptance event, slot, scope, reviewer or value')
    for name,point in gate.items():
        actual=answer[name]
        check((actual[:2] if actual else None)==point,k+' '+name)
    check(prediction(rows)==signature(a,answer),k+' reader differs from direct calls')
    return observed

def audit(base,data):
    results={}
    # Compute answers from deployment pins and logs alone, prior to opening reference traces.
    for name,g in data.items():
        a=g['anchor']
        for case,r in g['records'].items():
            results[name,case]=reader.read_events(a,r['logs'],complete=True)
    main=json.loads((base/'results/evm.json').read_bytes())
    extra=json.loads((base/'results/orders.json').read_bytes())
    check(not (set(main)&set(extra)) and len(main)==72 and len(extra)==244,'matrix')
    frozen=main|extra
    groups={v+'/'+m+'/'+r for m in POLICIES for (v,r) in (
        ('instrumented','allow'),('instrumented','replace'),('legacy','allow'))}
    check(set(data)==groups,'group coverage')
    states,term,events=Counter(),Counter(),Counter()
    reasons={policy:Counter() for policy in POLICIES}
    expected,observed={},{}
    seen=set()
    csvbuf=io.StringIO()
    out=csv.writer(csvbuf,lineterminator='\n')
    out.writerow('version policy rule case state reviewer answer admission appointment vote terminal client provider escrow txCount'.split())
    for name,g in sorted(data.items()):
        v,policy,rule=name.split('/')
        a=g['anchor']
        check(a['instrumented']==(v=='instrumented') and len(a['eligible'])==(2 if rule=='allow' else 1),name+' policy')
        check(len(g['records'])==(158 if v=='instrumented' and rule=='allow' else 3),name+' case count')
        for case,rec in sorted(g['records'].items()):
            finding=results[name,case]
            sig=signature(a,finding)
            out.writerow([v,policy,rule,case,*sig,*[pos(finding[k]) for k in ('admission','appointment','position')],
                          rec['outcome'],*rec['balances'],rec['receipts']])
            if case in ('X1','X2','X3'):
                check(v=='instrumented' and rule=='allow',case+' control outside scope')
                continue
            k=case+'/'+policy
            rows=frozen[k]
            actual=check_calls(k,a,rec,finding,rows)
            if v=='legacy':
                check(case in ('H17','H18','T1'),'unexpected legacy case')
                continue
            check(k not in seen,k+' duplicate')
            seen.add(k)
            expected[k],observed[k]=prediction(rows),sig
            term[rec['outcome']]+=1
            states[finding['state']]+=1
            events.update('original' if e[2]==a['parent'] else 'revision' for e in actual)
            if case.startswith('P') and finding['reviewer']==a['original']:
                vote=[r[2] for r in rows if r[1]=='Y1']
                check(len(vote)==1,k+' vote count')
                reasons[policy].update(vote)
    check(seen==set(frozen) and len(seen)==316,'incomplete comparison')
    check(events=={'original':316,'revision':40},'event count')
    checks={}
    examples={}
    for policy in POLICIES:
        check(reasons[policy]=={'ACCEPT':4,'NO_MANDATE':8,'NO_ROUND':8},policy+' return counts')
        new='instrumented/'+policy+'/allow'
        old='legacy/'+policy+'/allow'
        r=data[new]['records']
        l=data[old]['records']
        def logs(rs,key):
            return rs[key]['logs']
        check(logs(l,'H18')==logs(l,'T1') and len(logs(l,'T1'))==7,policy+' legacy')
        check(logs(r,'H18')==logs(r,'T1')[:-1] and len(logs(r,'H18'))==8,policy+' prefix')
        check(logs(r,'T1')[-1]['topics'][0]==reader.VOTE and results[new,'T1']['position']==[13,5,6],policy+' retry')
        for ca,cb in [('H18','X1'),('H17','X2'),('H18','X3')]:
            check(logs(r,ca)==logs(r,cb) and results[new,ca]==results[new,cb],policy+' silent '+cb)
            check(r[ca]['outcome']==r[cb]['outcome'] and r[ca]['balances']==r[cb]['balances'],policy+' '+cb)
        check(r['H18']==r['X3'] and r['H18']['blocks']==r['X1']['blocks'] and r['T1']['blocks']==r['X2']['blocks'],policy+' controls')
        check(r['T1']['outcome']=='C97' and r['H18']['outcome']=='F101',policy+' disposition')
        checks[policy]=dict(legacyH18EqualsT1=True,patchedT1AddsOneVoteToH18=True,
            patchedX1EqualsH18=True,patchedX3EqualsH18=True,patchedX2EqualsH17=True)
        examples[policy]={version:{case:dict(finding=results[k,case],coreOutcome=run['outcome'],
                 projectedLogsSHA256=sha(packed(run['logs'])),evaluatorLogCount=len(run['logs']))
               for case,run in data[k]['records'].items() if case in ('H17','H18','T1','T2','X1','X2','X3','H5','H19')}
               for version,k in [('legacy',old),('instrumented',new)]}
    all_rows=[r for g in data.values() for r in g['records'].values()]
    summary=dict(inputsSHA256=sha(packed(data)),totalRuns=len(results),
                 scenarioReceipts=sum(r['receipts'] for r in all_rows),
                 emittedEvaluatorLogs=sum(len(r['logs']) for r in all_rows),
                 frozenComparison=dict(matched=len(seen),steps=sum(map(len,frozen.values())),states=states,
                    terminalOutcomes=term,acceptanceEvents=events),
                 permutationSubsetsWithA=dict(reasons),reasonSource='Separate frozen call returns',
                 additionalRuns=dict(legacy=6,silentControls=6),logProjectionComparisons=checks)
    check(len(results)==328,'run count')
    files={'summary.json':pretty(summary),'findings.csv':csvbuf.getvalue().encode(),'pairs.json':pretty(examples)}
    for version in ('legacy','instrumented'):
        g=data[version+'/window/allow']
        for case in ('H17','H18','T1') if version=='legacy' else ('H17','H18','T1','X1','X2','X3'):
            r=g['records'][case]
            # Stop at the end of tick 90, prior to any observed payout.
            boundary=next(b for t,b,n in r['blocks'] if t==90)
            stream=[log for log in r['logs'] if reader.position(log)[0]<=boundary]
            sample={'anchor':g['anchor'],'logs':stream}
            check(reader.read_events(**sample,complete=True)==results[version+'/window/allow',case],
                  'prefix result differs for '+case)
            check(reader.read_events(**sample,complete=False)['state']=='INDETERMINATE','unknown coverage')
            files['examples/'+version+'-'+case+'.json']=pretty(sample)
    return files,dict(expected=expected,observed=observed)
