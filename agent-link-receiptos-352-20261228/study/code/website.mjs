// Create new synthetic ReceiptOS test packets or replay the saved ones.
// A generator run uses a fresh local keypair, never a caller or provider key.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {generateKeyPairSync,sign,createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../',import.meta.url));
const home=path.resolve(process.argv[2]);
const load=f=>JSON.parse(fs.readFileSync(path.join(root,f)));
const write=(f,x)=>fs.writeFileSync(path.join(root,f),JSON.stringify(x,null,2)+'\n',{flag:'wx'});
const sha=b=>createHash('sha256').update(b).digest('hex');
const meta=load('data/site.json');
for (const [rel,h] of Object.entries(meta.selected_runtime_sources))
  assert.equal(sha(fs.readFileSync(path.join(home,rel))),h,rel);
const get=n=>import(pathToFileURL(path.join(home,'src',n+'.mjs')).href);
const {verify}=await get('core/verify');
const {canonicalize,digest}=await get('core/common');
const {requestSurface}=await get('core/claim-surface');
const {signingBytesV2}=await get('core/authenticity-v2');
const {buildRvrEvidence}=await get('adapters/rvr');
const {buildCrystalEvidence}=await get('adapters/crystal');
const {rows,job}=load('results/cases.json');
const plans=[
  ['01-summary','summary','SA','SD','VERIFIED'],
  ['02-references','references','SA','SD','CONTRADICTED'],
  ['03-order','references','SA','AS','VERIFIED'],
  ['04-wrong-scope','summary','SA','SD','CONTRADICTED'],
];
const generate=process.argv.includes('--new');
const keys=generate?generateKeyPairSync('ed25519'):null;
const fixtureKeyId='synthetic-operator-agent-link-review';
const authority={id:fixtureKeyId,class:'INDEPENDENT_RECOMPUTATION'};
const required=['INTEGRITY','AUTHENTICITY','SUBJECT_BINDING','RECOMPUTATION','EVIDENCE_SUFFICIENCY','SEMANTIC_COMPATIBILITY'];
const reports=[];
let first;
for(const [id,axis,left,right,outcome] of plans){
  const expected=canonicalize(rows[left][axis]);
  const artifact=canonicalize(rows[right][axis]);
  const target=sha(expected), observed=sha(artifact);
  const directory='packets/'+id;
  const requestFile=directory+'/request.json', bundleFile=directory+'/bundle.json';
  let request,bundle;
  if(generate){
    if(id==='04-wrong-scope'){
      request=structuredClone(first.request);
      request.scope={evidence_member:'signed-payload-references'};
      bundle=first.bundle;
    }else{
      const publicInfo=keys.publicKey.export({type:'spki',format:'der'}).toString('base64');
      request={schema:'receiptos.verify.request.v2',verification_profile:'receiptos.verify.generic.v2',adapter:'rvr',
        claim:{id:'agent-link:'+axis+'-equals-SA',kind:'SHA256_EQUALS',parameters:{expected_digest:target}},
        subject:{kind:'synthetic-agent-link-export-comparison',id:'job:'+job,version:'1',artifact_digest:observed},
        scope:{evidence_member:'artifact'},authority,
        policy:{id:'local-agent-link-comparison',version:'1',
          trusted_keys:[{id:fixtureKeyId,spki_base64:publicInfo}],accepted_authorities:[authority],
          required_layers:required,minimum_grade:'LOCAL_RECOMPUTATION',verification_time:1,
          established_assumptions:[],dependency_results:[]},
        version:'1',time:{not_before:0,not_after:2},assumptions:[],dependencies:[],
        evidence_requirements:['artifact','adapter-input','native-result','execution'],
        evidence:['artifact','adapter-input','native-result'],requested_guarantees:[]};
      const adapter=await buildRvrEvidence(artifact.toString('base64'),target);
      const crystal=await buildCrystalEvidence({session_id:'agent-link-synthetic-'+id,
        task:{title:'Local comparison of supplied '+axis},changes:{files_changed:[axis+'.json'],diff_sha256:observed},
        metadata:{generated_by:'agent-link-fixture-review',message_count:0,diff_count:0,
          job,view:axis,expected_digest:target,observed_digest:observed}});
      const entries=[['artifact',artifact],['adapter-input',canonicalize(adapter)],['native-result',canonicalize(adapter.originalBundle.canonicalResult)]];
      const payload={crystal,adapter,guarantees:null,continuity:null};
      const statement={schema:'receiptos.verify.statement.v2',verification_profile:request.verification_profile,
        adapter:'rvr',surface:structuredClone(requestSurface(request)),asserted_result:target===observed?'PASS':'FAIL',
        evidence_manifest:entries.map(([id,b])=>({id,role:id,digest:sha(b),size:b.length})),payload_digest:digest(payload),
        crypto:{provider:'ed25519',key_id:fixtureKeyId}};
      bundle={schema:'receiptos.verify.bundle.v2',canonicalization_profile:'receiptos.verify.canonical-json.v1',
        statement,signature_base64:sign(null,signingBytesV2(statement),keys.privateKey).toString('base64'),
        evidence:entries.map(([id,b])=>({id,bytes_base64:b.toString('base64')})),payload};
    }
  }else{
    request=load(requestFile);bundle=load(bundleFile);
  }
  if(id==='01-summary')first={request,bundle};
  if(id==='04-wrong-scope'){
    assert.deepEqual(bundle,first.bundle);
    assert.deepEqual({...request,scope:first.request.scope},first.request);
    assert.notDeepEqual(request.scope,first.request.scope);
  }
  assert.equal(request.claim.parameters.expected_digest,target);
  assert.equal(request.subject.artifact_digest,observed);
  assert.equal(request.subject.id,'job:'+job);
  assert.equal(request.policy.trusted_keys[0].spki_base64,first.request.policy.trusted_keys[0].spki_base64);
  assert.deepEqual(Buffer.from(bundle.evidence.find(e=>e.id==='artifact').bytes_base64,'base64'),artifact);
  const report=await verify(request,bundle);
  const l=report.layers;
  const row={id,axis,left,right,expected_sha256:target,observed_sha256:observed,
    overall:report.overall,reasons:report.reason_codes,
    crystal:l.INTEGRITY?.status,signature:l.AUTHENTICITY?.status,subject:l.SUBJECT_BINDING?.status,
    native:l.RECOMPUTATION?.semanticOutcome,replay:l.RECOMPUTATION?.status,
    compatibility:l.SEMANTIC_COMPATIBILITY?.status,abi:l.SEMANTIC_COMPATIBILITY?.observedSemanticPair,
    evidence:l.EVIDENCE_SUFFICIENCY?.status,
    guarantee:l.GUARANTEE_PRESERVATION?.status,packet_digest:digest(bundle)};
  console.log(id,row.overall,row.native,row.replay,row.compatibility);
  if(report.overall!==outcome || row.crystal!=='VERIFIED' || row.signature!=='VERIFIED'){
    console.error(JSON.stringify([row, l.INPUT,l.INTEGRITY?.reasonCodes,l.RECOMPUTATION?.reasonCodes]).slice(0,1700));
    throw Error('Unexpected verifier result');
  }
  assert.equal(row.replay,'REPRODUCED');
  assert.equal(row.native,target===observed?'VERIFIED':'REFUTED');
  assert.equal(row.compatibility,id==='04-wrong-scope'?'CONTRADICTED':'COMPATIBLE');
  assert.equal(row.guarantee,'NOT_REQUESTED');
  assert.equal(row.evidence,'SUFFICIENT');
  assert.equal(row.subject,'VERIFIED');
  reports.push(row);
  if(generate){
    fs.mkdirSync(path.join(root,directory),{recursive:true});
    write(requestFile,request);write(bundleFile,bundle);
  }
}
if(generate)write('results/receiptos.json',reports);
else assert.deepEqual(reports,load('results/receiptos.json'));
