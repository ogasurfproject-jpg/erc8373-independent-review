"""Offline verification of this review bundle and its native, optional replays."""
import argparse
import csv
from functools import lru_cache
import hashlib
from io import StringIO
from pathlib import Path
import subprocess
import sys
from compare import audit, load, require, canon, R, HERE, NAMES, PUBLISHED, FRESH, FIRST, ARCHIVE

def count_orders(edges, nodes):
    @lru_cache(None)
    def ways(done):
        if done == nodes:
            return 1
        return sum(ways(done|{k}) for k in nodes-done
                   if all(x in done for x,y in edges if y==k))
    return ways(frozenset())

def verify_graph():
    evidence=load(R/'orders.json')
    ind=load(R/'independent.json')['node']
    require(len(evidence['references'])==8 and evidence['occurrence_count']==13,'graph size')
    for pair,item in evidence['pairs'].items():
        edges=tuple(map(tuple,item['earlier_reference_then_dependent']))
        nodes=frozenset(n for edge in edges for n in edge)
        require(sorted(evidence['references'][n] for n in nodes)==ind[pair]['reading']['references'],pair)
        counts=item['possible_topological_orders']
        require(len(counts)==2 and sum(counts.values())==count_orders(edges,nodes),pair)
        for first, expected in counts.items():
            second=next(n for n in counts if first!=n)
            witness=item['witness_order_for_each_first_terminal'][first]
            constrained=edges+((first,second),)
            require(count_orders(constrained,nodes)==expected>0,pair)
            require(set(witness)==nodes and len(witness)==len(nodes),pair)
            require(all(witness.index(x)<witness.index(y) for x,y in constrained),pair)

def table():
    ind=load(R/'independent.json')
    stream=StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['case','original_case','files','code','status','outcome','distinct_signed_payloads',
        'authorization','reason_if_rejected','local_python_vs_node','release_python_vs_local','release_node_vs_local'])
    label={v:k for k,v in NAMES.items()}
    for name,entry in ind['python'].items():
        reading=entry['reading'] or {}
        writer.writerow([name,label.get(name,''),name.split('-')[-1],
            'wrong' if name.startswith('wrong-') else 'matching',
            'no_verdict' if not reading else 'review_required' if reading['review'] else 'verified',
            reading.get('outcome',''),reading.get('distinct_records',''),reading.get('authorization',''),
            entry.get('reason',''),'match','match','match'])
    return stream.getvalue().encode('utf8')

def receipts():
    d=load(R/'upstream-scores.json')
    for name,h in {**PUBLISHED,'local-release-windows.json':FRESH}.items():
        score=d[name]
        require(score['report']==h and score['passed']==score['checks']==34 and score['failures']==[],name)
    require('Ran 7 tests' in d['upstream_scorer_tests'] and d['upstream_scorer_tests'].strip().endswith('OK'),'test_score')
    require(load(R/'SECOND.json')['first_record_sha256']==FIRST,'chronology')
    require(load(R/'FIRST.json')['inputs']['AgentLink-First-Link-MCP-1.3.0.zip']==ARCHIVE,'archive metadata')

def manifest():
    files={}
    for line in (HERE/'SHA256SUMS').read_text('utf8').splitlines():
        h,rel=line.split('  ',1)
        require(rel not in files and (HERE/rel).resolve().is_relative_to(HERE),'path')
        files[rel]=h
    for rel,h in files.items():
        require(hashlib.sha256((HERE/rel).read_bytes()).hexdigest()==h,rel)
    print(len(files),'listed files matched the package manifest.',flush=True)

def main(args):
    manifest()
    assessed=audit(args.retained)
    saved=load(R/'comparison.json')
    require(all(canon(v)==canon(saved[k]) for k,v in assessed.items()),'scores')
    receipts()
    verify_graph()
    require(table()==(R/'matrix.csv').read_bytes(),'matrix')
    print('Local data matched the 34 original checks and all 64 extended checks. Order counts verified.',flush=True)
    if args.retained:
        print('Both original retained files matched their published pins and all 34 rows each.',flush=True)
    if args.release_readers:
        require(args.archive is not None,'--archive is needed')
    if args.archive:
        archive=str(args.archive.resolve())
        def run(script,*extra):
            subprocess.run([sys.executable,'-B',str(HERE/script),archive,*extra],check=True)
        run('independent/run.py','--node',args.node)
        run('orders.py')
        if args.release_readers:
            run('interop.py','--node',args.node)
    print('Selected checks complete.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--retained',type=Path,help='read original pinned ubuntu.json and windows.json from this directory')
    ap.add_argument('--archive',type=Path,help='recompute from the original 71127-byte release ZIP')
    ap.add_argument('--release-readers',action='store_true',help='also execute the two pinned release readers')
    ap.add_argument('--node',default='node')
    main(ap.parse_args())
