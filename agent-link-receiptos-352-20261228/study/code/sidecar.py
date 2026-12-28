"""A proposed optional index for the supplied exports. No change to a released report."""
import sys, json
from itertools import combinations
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import derive, enc, fmt, ROOT, sha, need, read

def extension(row):
    # Hash the exact reference view used by the ReceiptOS verifier.
    # Unique sorted payload identifiers, in the local versioned envelope.
    refs=row['references']
    need(refs['signed_payload_refs']==sorted(set(refs['signed_payload_refs'])),'reference order')
    return {'referenceViewSha256':sha(enc(refs))}

def assess():
    data=derive()
    rows=data['rows']
    lookup=read('orders.json')['references']
    exports={key:extension(row) for key,row in rows.items()}
    def evaluate(labels):
        kept=[]; conflated=[]; split=[]
        for a,b in combinations(rows,2):
            same=labels[a]==labels[b]
            # Fixture oracle is independent of the digests.
            expected=set(a)==set(b)
            if same and expected: kept.append([a,b])
            if same and not expected: conflated.append([a,b])
            if not same and expected: split.append([a,b])
        return dict(unique_views=len({enc(v) for v in labels.values()}),
                    same_inputs_retained=kept,distinct_inputs_combined=conflated,same_inputs_split=split)
    released=evaluate({key:r['summary'] for key,r in rows.items()})
    indexed=evaluate({key:[r['summary'],exports[key]] for key,r in rows.items()})
    typed=evaluate({key:[r['summary'],r['statements']['terminal_observations']] for key,r in rows.items()})
    need(released['unique_views']==5 and indexed['unique_views']==6 and typed==indexed,'classes')
    need(len(released['distinct_inputs_combined'])==4 and not indexed['distinct_inputs_combined'],'distinct')
    need(released['same_inputs_retained']==indexed['same_inputs_retained'] and
         len(indexed['same_inputs_retained'])==6 and not indexed['same_inputs_split'],'invariance')
    left,right=[set(rows[k]['references']['signed_payload_refs']) for k in ('SA','SD')]
    need(len(left&right)==6 and left-right=={lookup['accept']} and right-left=={lookup['dispute']},'difference')
    # Hashing only the released report again cannot restore a lost distinction.
    rehashed=evaluate({key:sha(enc(r['summary'])) for key,r in rows.items()})
    need(rehashed==released,'rehashed report')
    return dict(sidecars=exports,released=released,rehashed_report=rehashed,with_reference_index=indexed,
                with_typed_observations=typed,shared=sorted(left&right),only_SA=sorted(left-right),only_SD=sorted(right-left))

if __name__=='__main__':
    experiment=assess()
    out=ROOT/'results'/'sidecar.json'
    if '--save' in sys.argv:out.write_bytes(fmt(experiment))
    else:need(out.read_bytes()==fmt(experiment),'sidecar')
    for label in ('released','rehashed_report','with_reference_index','with_typed_observations'):
        r=experiment[label]
        print(label,r['unique_views'],'classes,',len(r['distinct_inputs_combined']),'merged distinct pairs,',len(r['same_inputs_split']),'split equivalent pairs')
