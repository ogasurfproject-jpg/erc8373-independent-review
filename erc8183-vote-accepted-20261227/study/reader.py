"""Offline evidence of a revised vote for the pinned one-revision evaluator.

Input is a trusted deployment/round anchor and a block-bounded evaluator log stream.
The reader never takes call inputs, verdict returns, an end-of-round actor or a case name.
"""
import re

OPEN='0xfe67f63b3263b72354306b261a95283ca12758892dd0727e292205e2f52c39aa'
APPOINT='0xb21b5c0fc6a831f102cc51c4d488fac0175fb12934ede11bb40537eac4449406'
VOTE='0x3ac6bbab9dcbf72fe9811542635d49a34d7f8e76c9e1c12f0680494513f02c13'
CONFLICT='0x3d87c4187abacaed9dc096cf6b8c4e130a46e375f7ee3951fa10231166617f42'
CONSENT='0xa9af5f6fea9d4637f344169a753bc3658ff62ad1b1ed8d721ad2a9565a7a581d'

def need(ok):
    if not ok:
        raise ValueError('inconsistent event stream')

def word(x):
    need(isinstance(x,str) and re.fullmatch(r'0x[0-9a-fA-F]{64}',x))
    return x.lower()

def addr(x):
    need(isinstance(x,str) and re.fullmatch(r'0x[0-9a-fA-F]{40}',x) and int(x,16)>0)
    return x.lower()

def indexed_address(x):
    need(word(x)[2:26]=='0'*24)
    return addr('0x'+x[-40:])

def position(log):
    keys=('blockNumber','transactionIndex','logIndex')
    if log.get('removed',False) is not False or any(k not in log for k in keys):
        raise LookupError('incomplete')
    values=[log[k] for k in keys]
    if not all(isinstance(x,str) and re.fullmatch('0x[0-9a-fA-F]+',x) for x in values):
        raise LookupError('missing position')
    return [int(x,16) for x in values]

def read_events(anchor,logs,*,complete):
    def empty(state):
        return dict(state=state,reviewer=None,answer=None,position=None,appointment=None,admission=None)
    if complete is not True:
        return empty('INDETERMINATE')
    if anchor.get('instrumented') is not True:
        return empty('UNOBSERVABLE')
    try:
        expected=addr(anchor['evaluator'])
        parent=word(anchor['parent'])
        scope=word(anchor['revision'])
        content=word(anchor['content'])
        original=addr(anchor['original'])
        eligible={addr(a) for a in anchor['eligible']}
        need(parent!=scope and len(eligible)>0)
        chosen=[(position(x),x) for x in logs if addr(x['address'])==expected]
        chosen.sort(key=lambda pair:pair[0])
        last=None
        state=empty('NO_REVISION')
        old_accepted=old_conflict=False
        for pos,log in chosen:
            if last and last[0]==pos[0]:
                need(last[2]<pos[2])  # block-wide indices must increase even across txs
            last=pos
            signature,subject,param=map(word,log['topics'])
            data=log['data']
            if signature==CONSENT:
                # The pinned evaluator enforces the two consents. Read the resulting events.
                continue
            if signature==OPEN:
                need(old_conflict and state['state']=='NO_REVISION')
                need(subject==parent and param==scope and word(data)==content)
                state.update(state='NO_APPOINTMENT',admission=pos)
                continue
            actor=indexed_address(param)
            if signature==APPOINT:
                need(subject==scope and actor in eligible and data=='0x')
                need(state['state']=='NO_APPOINTMENT')
                state.update(state='APPOINTED_NO_ACCEPTANCE',reviewer=actor,appointment=pos)
                continue
            need(signature in (VOTE,CONFLICT))
            if signature==VOTE:
                answer=int(word(data),16)
                need(answer in (0,1))
            else:
                need(data=='0x')
            if subject==parent:
                need(state['state']=='NO_REVISION' and actor==original)
                if signature==VOTE:
                    need(not old_accepted)
                    old_accepted=True
                else:
                    need(old_accepted and not old_conflict)
                    old_conflict=True
                continue
            need(subject==scope and actor==state['reviewer'])
            if signature==VOTE:
                need(state['state']=='APPOINTED_NO_ACCEPTANCE')
                state.update(state='ACCEPTED',answer=bool(answer),position=pos)
            else:
                need(state['state']=='ACCEPTED')
                state.update(state='ACCEPTED_THEN_CONFLICT')
        return state
    except LookupError:
        return empty('INDETERMINATE')
    except (ValueError,TypeError,AttributeError):
        return empty('INCONSISTENT')

def main():
    import argparse, json
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path,help='JSON object containing only anchor and logs')
    parser.add_argument('--complete',action='store_true',
                        help='The caller confirms full coverage from activation through the chosen endpoint')
    args=parser.parse_args()
    pair=json.loads(args.input.read_bytes())
    if set(pair)!={'anchor','logs'}:
        parser.error('Expected only anchor and logs')
    finding=read_events(pair['anchor'],pair['logs'],complete=args.complete)
    print(json.dumps(finding,indent=2))

if __name__=='__main__':
    main()
