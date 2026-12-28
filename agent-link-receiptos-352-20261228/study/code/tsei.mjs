// Scope is a fixed synthetic request. TSEI is a separate comparison, outside the site verifier.
import {readFileSync, writeFileSync} from 'node:fs';
import {isDeepStrictEqual as eq} from 'node:util';
import {defineTransformationProfileV0} from '../tools/cr/src/receiptos/challenge/transformation-stability.ts';
import {defineCoverageProfileV0,evaluateTransformationStabilityWithCoverageV0} from '../tools/cr/src/receiptos/challenge/transformation-stability-coverage.ts';
const path = name => new URL('../results/'+name+'.json',import.meta.url);
const data=JSON.parse(readFileSync(path('cases')));
const coverage=defineCoverageProfileV0({same_type:true,history_sensitive_policy:'classify',
  declarations:[{selector:'projection',targetClass:'N'},{selector:'policy',targetClass:'S'},
    {selector:'fileOrder',targetClass:'A'},{selector:'job',targetClass:'F'}]});
if (!coverage.ok) throw Error(JSON.stringify(coverage));
const read=x=>({state:'evaluated',value:x});
function observation(order,axis){
  // Keep order and duplication separate from the observation labels.
  const present=[...'SAD'].filter(c=>order.includes(c));
  const layout=[...order].map(c=>present.indexOf(c)).join(',');
  return {projection:JSON.stringify(data.rows[order][axis]),fileOrder:layout,policy:'export-pair-v1/'+axis,job:data.job};
}
async function check(a,b,axis,override={}) {
  const kind='agent-link-'+axis;
  const p=defineTransformationProfileV0({
    transformation_family:'observation-pair',history_sensitive_policy:'classify',
    transformation_profile_id:kind+'-v1',source_object_kind:kind,target_object_kind:kind,
    recompute_procedure_id:'read-'+axis+'-v1',comparison_rule_id:'exact-'+axis+'-v1',
    precondition:x=>({ok:x.job===data.job}),recompute_source:read,recompute_target:read,
    transform:()=>({...observation(b,axis),...override}),
    normative_projection:x=>x.projection,stability_projection:x=>x.policy,
    allowed_variant_projection:x=>x.fileOrder,forbidden_variant_projection:x=>x.job});
  return evaluateTransformationStabilityWithCoverageV0(coverage.profile,p,observation(a,axis));
}
const rows=[];
for (const {a,b,same} of data.pairs) for(const axis of Object.keys(same)) {
  const r=await check(a,b,axis);
  if (r.coverage?.universe_size!==4 || r.escalated_by_coverage ||
      !r.base.forbidden_variant_match || !r.base.stability_match ||
      r.classification!==(same[axis]?'stable':'violation')) throw Error(JSON.stringify(r).slice(0,800));
  rows.push({a,b,axis,classification:r.classification,coverage:r.coverage.universe_size});
}
const other=await check('SA','AS','summary',{job:'other-synthetic-scope'});
if (other.classification==='stable' || other.base.forbidden_variant_match) throw Error('Unexpected scope match');
const output={rows,different_job_control:{classification:other.classification,forbidden_variant_match:other.base.forbidden_variant_match}};
if(process.argv.includes('--save'))writeFileSync(path('tsei'),JSON.stringify(output,null,2)+'\n');
else if (!eq(output,JSON.parse(readFileSync(path('tsei')))))throw Error('TSEI mismatch');
console.log('TSEI comparisons',rows.length,'stable',rows.filter(r=>r.classification==='stable').length,'scope control',other.classification);
