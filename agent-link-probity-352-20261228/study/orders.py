"""Explore precedence from references between signed payloads in these three fixed pairs."""
from pathlib import Path
import argparse
import json
import tempfile
from itertools import permutations
from independent.run import require, stage, sha, FILES, encode
from compare import load, R, FIRST

def measure(archive):
    originals=load(R/'independent.json',load(R/'FIRST.json',FIRST)['files']['results/independent.json'])
    inputs={}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        stage(archive,root)
        for letter in 'SAD':
            inputs[letter]=json.loads((root/FILES[letter]).read_bytes())
    byref={}
    labels={}
    indexes={}
    for letter,doc in inputs.items():
        names={}
        for k,env in doc.items():
            if k=='format':
                continue
            p=env['p']
            b=b'AgentLink/Federation/3.7\n'+json.dumps(p,sort_keys=True,separators=(',',':')).encode('ascii')
            ref=sha(b)
            name=p.get('decision',k)
            require(byref.setdefault(ref,env)==env and labels.setdefault(ref,name)==name,'shared envelope bytes')
            names[name]=ref
        require(sorted(names.values())==originals['python'][letter]['reading']['references'],letter)
        indexes[letter]=names
    require(set(byref[r]['p']['at'] for r in byref)=={1798386604},'timestamp')
    require(len(byref)==8 and len(set(labels.values()))==8,'ids')
    require(inputs['S']['claim']==inputs['A']['claim']==inputs['D']['claim'],'shared claim')
    pairs={}
    for case,left,right in [('SA','noticed','accept'),('SD','noticed','dispute'),('AD','accept','dispute')]:
        a,b=[indexes[c] for c in case]
        names={**a,**b}
        require(sorted(names.values())==originals['node'][case]['reading']['references'],case)
        links=set()
        for name,r in names.items():
            for field,val in byref[r]['p'].items():
                if field in {'claim','stop','job','answer','service'}:
                    ancestor=labels[val]
                    require(ancestor in names and names[ancestor]==val,'unresolved link')
                    links.add((ancestor,name))
        # These are possible dependency orderings of the statements, not event timestamps.
        first={left:[],right:[]}
        for order in permutations(sorted(names)):
            rank={v:i for i,v in enumerate(order)}
            if all(rank[x]<rank[y] for x,y in links):
                first[min((left,right),key=rank.get)].append(list(order))
        require(all(first.values()),'terminal precedence already fixed')
        pairs[case]={'shared':sorted(a.keys() & b.keys()),'union_size':len(names),
                     'earlier_reference_then_dependent':[list(x) for x in sorted(links)],
                     'possible_topological_orders':{k:len(v) for k,v in first.items()},
                     'witness_order_for_each_first_terminal':{k:v[0] for k,v in first.items()}}
    return dict(scope='signed references only, no relay timestamps or execution data',
                signed_at=1798386604, occurrence_count=sum(map(len,indexes.values())),
                references={v:k for k,v in labels.items()},pairs=pairs)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('archive',type=Path)
    ap.add_argument('--save',type=Path)
    args=ap.parse_args()
    doc=measure(args.archive)
    if args.save:
        with args.save.open('xb') as f:f.write(encode(doc))
    else:
        require(encode(doc)==(R/'orders.json').read_bytes(),'order evidence differs')
    for case,r in doc['pairs'].items():
        print(case,'shared',r['shared'],'union',r['union_size'],'orderings by first terminal',r['possible_topological_orders'])
