"""A finite application policy. Times are offsets from the job origin."""
from pathlib import Path

def expand(text):
    steps=[]
    for part in text.split(','):
        t,*actions=part.split()
        if not actions or (steps and int(t)<steps[-1][0]):
            raise ValueError('Malformed event order')
        steps.extend((int(t),action) for action in actions)
    return steps

def evaluate(rule, events, cutoff):
    # A already activated by an observer at 79. Each row has a fresh escrow.
    a = 'A'
    round_no = first = accepted = version_mask = 0
    disqualified = [False,False]
    approvals = {'A':set(),'B':set()}
    code = ''
    balances = [0,0,100]
    history=[]
    transfers=0
    before=None
    def step(t, op):
        nonlocal a,round_no,first,accepted,version_mask,code,balances,transfers,before
        if op=='E':
            before=balances[:]
            return 'OBSERVE'
        if code:
            return 'TERMINAL'
        if op=='F':
            if t<100:
                return 'EARLY'
            balances=[100,0,0]
            code='F'+str(t)
            transfers+=1
            return 'REFUND'
        if op=='S':
            if disqualified[round_no]:
                return 'VOID'
            if not first:
                return 'NO_VERDICT'
            if t<accepted+5:
                return 'WAIT'
            if t>=100:
                return 'EXPIRED'
            code=('C' if first==1 else 'R')+str(t)
            balances=[0,100,0] if first==1 else [100,0,0]
            transfers+=1
            return 'COMPLETE' if first==1 else 'REJECT'
        if op in ('PP','PC','PX','P0','C0'):
            if round_no:
                return 'USED'
            if not disqualified[0]:
                return 'NO_CONFLICT'
            if t>90:
                return 'TOO_LATE'
            if op.endswith('0'):
                return 'UNCHANGED'
            # PX is a client approval for a different candidate digest, with no matching provider.
            version_mask |= {'PC':1,'PP':2,'PX':4}[op]
            if version_mask & 3 != 3:
                return 'PROPOSED'
            a=None
            round_no=1
            first=accepted=0
            return 'ADMIT'
        if op in ('CA','PA','CB','PB','XA','CX'):
            if not round_no:
                return 'NO_ROUND'
            if t>90:
                return 'TOO_LATE'
            if op=='XA':
                return 'NOT_PRINCIPAL'
            if op=='CX':
                return 'STALE_ROUND'
            candidate=op[1]
            if rule=='replace' and candidate=='A':
                return 'BARRED'
            if a:
                return 'USED'
            approvals[candidate].add(op[0])
            if len(approvals[candidate])!=2:
                return 'NOMINATE'
            a=candidate
            return 'APPOINT'
        if op not in ('Y0','N0','Y1','N1','YB','NB'):
            raise ValueError(op)
        if op[1]!='0' and not round_no:
            return 'NO_ROUND'
        if op[1]=='0' and round_no:
            return 'STALE_ROUND'
        if a is None:
            return 'NO_MANDATE'
        if a!=('B' if op[1]=='B' else 'A'):
            return 'OTHER_ACTOR'
        if disqualified[round_no]:
            return 'VOID'
        bit=1 if op[0]=='Y' else 2
        if not first:
            if t>90:
                return 'TOO_LATE'
            first=bit
            accepted=t
            return 'ACCEPT'
        if first==bit:
            return 'REPEAT'
        if cutoff and t>=accepted+5:
            return 'LATE_EVIDENCE'
        disqualified[round_no]=True
        return 'CONFLICT'

    for t,op in expand(events)+[(100,'E'),(101,'F')]:
        reason=step(t,op)
        state={'':2,'C':3,'R':4,'F':5}[code[:1]]
        actor='-' if round_no==0 else a or 'D'
        history.append([t,op,reason,actor,accepted,int(disqualified[0]),
                        int(disqualified[1]),state,*balances])
    return dict(outcome=code,appointment=history[-1][3],beforeRefund=before,
                balances=balances,originalConflict=disqualified[0],
                transfers=transfers,acceptedAt=accepted,steps=history)

def definitions():
    lines=Path(__file__).with_name('cases.txt').read_text(encoding='utf8').splitlines()
    return [line.split('|') for line in lines if line and not line.startswith('#')]

def matrix():
    return {k+'/'+p:evaluate(rule,events,p=='window')
            for k,rule,events,*_ in definitions() for p in ('window','untilSettlement')}
