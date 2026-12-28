"""Cross-check the saved measurements against the public inputs and one another."""
from pathlib import Path
import json, csv, io, base64, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import ROOT,sha,enc,fmt,derive,run_prf,need
from sidecar import assess

def value(rel): return json.loads((ROOT/rel).read_bytes())
def result(name): return value('results/'+name+'.json')
def indexed(rows):
    idx={(row['a'],row['b'],row['axis']):row for row in rows}
    need(len(rows)==len(idx)==198,'pair coverage')
    return idx

def matrix():
    for file,pin in value('data/tool-pins.json').items():
        need(sha((ROOT/'tools'/file).read_bytes())==pin['sha256'],file)
    data=derive()
    need(data==result('cases'),'case inventory')
    controls=assess()
    need(controls==result('sidecar'),'proposed extension')
    prf=run_prf(data)
    need(prf==result('prf'),'PRF re-evaluation')
    tsei=result('tsei'); abi=result('abi'); rvr=result('rvr')
    need(tsei['different_job_control']==dict(classification='violation',forbidden_variant_match=False),'context')
    c=abi['controls']
    need(c['acknowledgement_as_execution']['status']=='CONTRADICTED' and
         c['no_evidence_basis']['status']=='INSUFFICIENT_EVIDENCE' and
         c['different_subject']['status']=='CONTRADICTED' and
         c['missing_v1_observation']=='UNVERIFIABLE','declaration controls')
    need(rvr['missing_evidence']['verificationOutcome']=='UNVERIFIABLE' and
         rvr['missing_evidence']['recomputationStatus']=='REPRODUCED','missing input')
    p,t,s,r=map(indexed,[prf['results'],tsei['rows'],abi['comparisons'],rvr['rows']])
    out=io.StringIO(newline='')
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow('left right projection equal prf tsei semantic_abi_direct rvr_outcome replay_current replay_against_left left_sha256 right_sha256'.split())
    for pair in data['pairs']:
        a,b=pair['a'],pair['b']
        for axis in ('summary','references','statements'):
            k=(a,b,axis)
            left,right=[sha(enc(data['rows'][q][axis])) for q in (a,b)]
            same=pair['same'][axis]
            status='PRESERVED' if same else 'VIOLATED'
            need((left==right)==same and p[k]['outcome']==status,k)
            need(t[k]['classification']==('stable' if same else 'violation') and t[k]['coverage']==4,k)
            need(s[k]['edge']==s[k]['v1_carried_observation']==status and s[k]['valid']==same and
                 s[k]['status']==('COMPATIBLE' if same else 'CONTRADICTED'),k)
            current,old=r[k]['self_replay'],r[k]['against_baseline']
            need([left,right]==[r[k]['reference_sha256'],r[k]['observed_sha256']],k)
            need(current['verificationOutcome']==old['verificationOutcome']==('VERIFIED' if same else 'REFUTED'),k)
            need(current['recomputationStatus']=='REPRODUCED' and
                 old['recomputationStatus']==('REPRODUCED' if same else 'DIVERGED'),k)
            writer.writerow([a,b,axis,str(same).lower(),status,t[k]['classification'],s[k]['status'],
                current['verificationOutcome'],current['recomputationStatus'],old['recomputationStatus'],left,right])
    return out.getvalue().encode('ascii')

def packet_check():
    cases=result('cases')['rows']
    web=result('receiptos')
    worker=result('worker-check')['cases']
    ids=['01-summary','02-references','03-order','04-wrong-scope']
    need([r['id'] for r in web]==[r['id'] for r in worker]==ids,'packets')
    for i,(row,record) in enumerate(zip(web,worker)):
        folder=ROOT/'packets'/row['id']
        req,bun=[json.loads((folder/name).read_bytes()) for name in ['request.json','bundle.json']]
        raw=json.dumps(dict(request=req,bundle=bun),separators=(',',':')).encode()
        need(len(raw)==record['input_bytes'] and sha(raw)==record['input_sha256'],'worker input')
        need(all(row[k]==record[k] for k in ['id','native','overall','replay','compatibility','reasons']),'worker output')
        need(sha(enc(bun))==row['packet_digest'],'bundle')
        axis='references' if i in (1,2) else 'summary'
        right='AS' if i==2 else 'SD'
        need([row[k] for k in ['axis','left','right']]==[axis,'SA',right],'binding')
        need(row['overall']==('CONTRADICTED' if i in (1,3) else 'VERIFIED') and
             row['native']==('REFUTED' if i==1 else 'VERIFIED') and row['replay']=='REPRODUCED' and
             row['compatibility']==('CONTRADICTED' if i==3 else 'COMPATIBLE'),'packet labels')
        need(all(row[k]=='VERIFIED' for k in ['subject','signature','crystal']) and
             row['guarantee']=='NOT_REQUESTED' and row['evidence']=='SUFFICIENT','layers')
        expected,observation=[enc(cases[k][axis]) for k in ('SA',right)]
        need(sha(expected)==req['claim']['parameters']['expected_digest']==row['expected_sha256'],'claim')
        need(sha(observation)==req['subject']['artifact_digest']==row['observed_sha256'],'subject')
        evidence={v['id']:base64.b64decode(v['bytes_base64'],validate=True) for v in bun['evidence']}
        need(len(evidence)==len(bun['evidence'])==len(bun['statement']['evidence_manifest'])==3,'members')
        need(evidence['artifact']==observation,'artifact bytes')
        for item in bun['statement']['evidence_manifest']:
            buf=evidence[item['id']]
            need(sha(buf)==item['digest'] and len(buf)==item['size'],'evidence')
        if i==0:first=(req,(folder/'bundle.json').read_bytes())
        if i==3:
            need(first[1]==(folder/'bundle.json').read_bytes(),'identical bundle')
            need(req['scope']!=first[0]['scope'] and {**req,'scope':first[0]['scope']}==first[0],'only scope')

if __name__=='__main__':
    b=matrix()
    if '--save' in sys.argv:(ROOT/'results/matrix.csv').write_bytes(b)
    else:need((ROOT/'results/matrix.csv').read_bytes()==b,'CSV')
    packet_check()
    print('66 pairs, 198 projection checks, all controls and four packet captures agree.')
