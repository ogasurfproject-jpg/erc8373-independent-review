// Direct adapter measurements. The four full ReceiptOS packets are in website.mjs.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const vf=path.resolve(process.argv[2]);
const local=name=>new URL('../'+name+'.json',import.meta.url);
const get=name=>JSON.parse(fs.readFileSync(local(name)));
const pins=get('data/site').selected_runtime_sources;
for(const [name,hash] of Object.entries(pins)){
  const b=fs.readFileSync(path.join(vf,name));
  assert.equal(createHash('sha256').update(b).digest('hex'),hash,name);
}
const adapter=name=>import(pathToFileURL(path.join(vf,'src/adapters',name+'.mjs')).href);
const {evaluateSemanticAbi}=await adapter('semantic-abi-v2');
const {evaluateGuarantees}=await adapter('prf');
const {rows,pairs,job}=get('results/cases');
const context={verification_time:1,established_assumptions:[],dependency_results:[],evidence_basis:['reader-output']};
function declaration(key,axis) {
  return {claim:{id:'agent-link.'+axis,kind:'EXACT_OBSERVATION',parameters:rows[key][axis]},
    subject:{kind:'supplied-signed-call',id:job,version:'1'},scope:{job,projection:axis},
    authority:{id:'synthetic-review',class:'INDEPENDENT_RECOMPUTATION'},
    policy:{id:'fixed-inputs',version:'1'},version:'1',time:{not_before:0,not_after:2},
    assumptions:[],dependencies:[],evidence_requirements:['reader-output']};
}
function check(expected,observed,options={}) {
  const r=evaluateSemanticAbi({expected,observed,context:{...context,...options}});
  return {status:r.status,edge:r.observedSemanticPair,valid:r.nativeResult.link?.valid??null,reasons:r.reasonCodes};
}
// This v1 product wrapper consumes the PRF observation. It does not derive another one.
function carry(axis,observation) {
  const g={id:'preserve-'+axis,authority_class:'INDEPENDENT_RECOMPUTATION',subject:job,
    scope:{axis},dependencies:[],assumptions:[],evidence_requirements:['comparison'],
    obligations:[{id:'equal',predicate:'Equal under the selected projection'}]};
  const ctx={basis_accepted:true,accepted_basis_id:'frozen-exports',supported_guarantee_ids:[g.id],
    authority_class:g.authority_class,established_assumptions:[],evidence_classes:['comparison'],
    obligation_results:{[g.id]:{equal:observation}}};
  return evaluateGuarantees([g],[g],{guarantees:[g]},ctx).status;
}
const comparisons=[];
const prf=get('results/prf').results;
for(const {a,b,same} of pairs) for(const [axis,matching] of Object.entries(same)){
  const r=check(declaration(a,axis),declaration(b,axis));
  assert.equal(r.status,matching?'COMPATIBLE':'CONTRADICTED',JSON.stringify(r));
  assert.equal(r.valid,matching);
  const p=prf.find(t=>t.a===a&&t.b===b&&t.axis===axis);
  const carried=carry(axis,p.outcome==='PRESERVED');
  assert.equal(carried,p.outcome);
  assert.equal(r.edge,p.outcome);
  comparisons.push({a,b,axis,...r,v1_carried_observation:carried});
}
const acknowledgement=declaration('S','statements');
const execution=structuredClone(acknowledgement);
execution.claim.parameters.terminal_observations=['EXECUTION_STOPPED'];
const controls={
  acknowledgement_as_execution:check(execution,acknowledgement),
  no_evidence_basis:check(acknowledgement,acknowledgement,{evidence_basis:[]}),
  different_subject:check(acknowledgement,{...acknowledgement,subject:{...acknowledgement.subject,id:'other'}}),
  missing_v1_observation:carry('references',undefined)
};
assert.equal(controls.acknowledgement_as_execution.status,'CONTRADICTED');
assert.equal(controls.no_evidence_basis.status,'INSUFFICIENT_EVIDENCE');
assert.equal(controls.different_subject.status,'CONTRADICTED');
assert.equal(controls.missing_v1_observation,'UNVERIFIABLE');
const output={comparisons,controls};
if(process.argv.includes('--save')) fs.writeFileSync(local('results/abi'),JSON.stringify(output,null,2)+'\n');
else assert.deepEqual(output,get('results/abi'));
console.log('Semantic ABI direct comparisons',comparisons.length,'compatible',comparisons.filter(x=>x.valid).length,controls);
