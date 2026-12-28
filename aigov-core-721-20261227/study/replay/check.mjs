// Independent reader of the published projections. Uses Node built-ins only.
import assert from 'node:assert/strict';
import { createHash, createPublicKey, verify } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const dir = process.argv[2] || fileURLToPath(new URL('../evidence/', import.meta.url));
const runtime = 'b5c898ec5218e21e39a0e42031c149a6f3a33e9d';
const sha = b => createHash('sha256').update(b).digest('hex');
const sorted = v => Array.isArray(v) ? v.map(sorted) :
  v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map(k => [k,sorted(v[k])])) : v;
const encode = v => Buffer.from(JSON.stringify(sorted(v)), 'utf8');
const eq = assert.deepStrictEqual;
const load = file => readFileSync(resolve(dir,file),'utf8').trimEnd().split(/\r?\n/);
const tool = 'resolve_ticket';
const ticket = 'T-17';
const binding = sha(encode({tool_name:tool, arguments:{ticket_id:ticket}, action_type:'ticket:resolve', resource_id:ticket}));
const common = ['core_chain_verifies','log_chain_links_are_continuous','every_receipt_matches_an_issued_authorization','one_receipt_per_authorization'];
const extra = ['authorization_signature','authorization_bound_to_ledger','authorization_scope'];
const verdicts = {reject:['DENY','approval_not_approved'], approve:['ALLOW','accepted'],
  unreachable:['INDETERMINATE','core_unavailable:TransportError']};

function summary(s, n, checks) {
  eq([s.core_commit,s.scenarios,s.evidence_checks,s.status],[runtime,n,checks,'PASS']);
  assert(Number.isFinite(s.elapsed_seconds) && s.elapsed_seconds >= 0);
}
function baseline(lines) {
  eq(lines.length,6);
  eq(lines[0],'Core binary and SDK wheel: SHA256 verified');
  const rows = lines.slice(1).map(l=>JSON.parse(l));
  summary(rows.pop(),4,22);
  const contract = [['rejected','reject','pending',0], ['approved','approve','resolved',1],
                    ['approved_noop','approve','resolved',0], ['core_unavailable','unreachable','resolved',0]];
  contract.forEach(([name,mode,observed_state,observed_effects],i)=>{
    const [decision,reason] = verdicts[mode], executed = mode==='approve';
    eq(rows[i],{case:name,decision,reason,observed_state,observed_effects,executed,receipt_recorded:executed,evidence_checks:executed?7:4});
  });
}
function validateGrant(row, receipt, records) {
  const {payload:p, signature, test_public_key} = row.grant;
  const pub = Buffer.from(test_public_key,'base64');
  eq(pub.length,32);
  const key = createPublicKey({key:{kty:'OKP',crv:'Ed25519',x:pub.toString('base64url')},format:'jwk'});
  const domain = 'aigov.execution_authorization.v1';
  eq(p.schema,domain);
  const msg = Buffer.concat([Buffer.from(domain + '\x00'),encode(p)]);
  assert(verify(null,msg,key,Buffer.from(signature,'base64')),'signed authorization');
  eq(p.approval_event_id,row.review_id);
  eq(p.run_id,row.run_id);
  eq(p.executor_audience,'executor:quickstart');
  eq(p.args_binding_hash,binding);
  eq(p.tool_name,tool);
  eq(p.policy_revision,'1');
  eq(p.consequential_record_hash,records.get(row.call_event_id));
  assert(/^auth_[a-f0-9]+$/.test(p.authorization_id));
  eq(receipt.execution_authorization_id,p.authorization_id);
  eq(receipt.args_binding_hash,binding);
  eq(receipt.tool_name,tool);
  eq(receipt.authenticated_role,'executor');
  eq(receipt.authenticated_principal,p.executor_audience);
  eq(receipt.outcome,'success');
  eq(receipt.result_digest,sha(encode(row.returned[0])));
  return 'exe_'+sha(p.authorization_id).slice(0,32);
}
function cell(row, initial, mode, response) {
  const allow=mode==='approve', changed=allow && initial==='pending';
  eq([row.initial,row.mode,row.response],[initial,mode,response]);
  eq([row.decision,row.reason],verdicts[mode]);
  eq([row.executed,row.receipt_recorded],[allow,allow]);
  eq(row.receipts.length,Number(allow));
  eq(row.evidence_checks,allow?7:4);
  eq(row.checks.map(([name,ok])=>{eq(ok,true);return name}).sort(),
    [...common,...(allow?extra:[])].sort());

  // Export array positions are deliberately not used to infer event chronology.
  const events = new Map(row.events);
  const records = new Map(row.chain.map(([id,hash])=>[id,hash]));
  eq(events.size,allow?4:2);
  eq(row.events.length,events.size);
  eq(row.chain.length,events.size);
  eq(new Set(events.keys()),new Set(records.keys()));
  for (let i=0;i<row.chain.length;i++) {
    assert(/^[a-f0-9]{64}$/.test(row.chain[i][1]));
    if(i) eq(row.chain[i][2],row.chain[i-1][1]);
  }
  const r = row.projected[row.review_id], q=row.projected[row.request_id];
  eq(events.get(row.request_id),'tool_approval_requested');
  eq(events.get(row.review_id),'human_approved');
  eq(r.decision,mode==='reject'?'reject':'approve');
  eq(r.request_event_id,row.request_id);
  eq(r.scope,'tool_execution');
  const projections = [q,r];
  if(allow) {
    eq(events.get(row.call_event_id),'consequential_tool_call');
    eq(events.get(row.receipts[0].id),'execution_receipt');
    const call=row.projected[row.call_event_id];
    eq(call.approval_event_id,row.review_id);
    projections.push(call);
  } else {
    eq(row.call_event_id,null);
    eq(row.grant,null);
  }
  eq(Object.keys(row.projected).length,projections.length);
  for (const p of projections) eq([p.tool_name,p.tool_call_id,p.args_binding_hash,p.policy_revision],[tool,row.call_id,binding,'1']);
  const before = {tickets:[[ticket,initial]],calls:[],changes:[]};
  for(const phase of ['start','requested','reviewed','decided']) eq(row.snapshots[phase],before);
  const after = row.snapshots.finished;
  assert(after && Array.isArray(after.tickets) && Array.isArray(after.changes) && Array.isArray(after.calls),
         'missing final observation');
  // Compare actual row values and the trigger history before interpreting return data.
  eq(after.tickets,[[ticket,changed?'resolved':initial]]);
  eq(after.changes,changed?[[ticket,'pending','resolved']]:[]);
  eq(row.returned,allow?[response==='ack'?{acknowledged:true}:{changed}]:[]);
  const calls=allow?[validateGrant(row,row.receipts[0].payload,records)]:[];
  eq(row.attempted,calls);
  eq(after.calls,calls);
  return {case:row.case,review:r.decision,decision:row.decision,invocations:calls.length,
    receipts:row.receipts.length,before:initial,after:after.tickets[0][1],changes:after.changes.length,
    result_digest:row.receipts[0]?.payload.result_digest ?? null};
}
function inspect(raw) {
  eq(raw.length,9);
  summary(raw.at(-1),8,44);
  const rows=raw.slice(0,-1);
  const byName=new Map(rows.map(r=>[r.case,r]));
  eq(byName.size,8);
  eq(new Set(rows.map(r=>r.run_id)).size,8);
  eq(new Set(rows.map(r=>r.call_id)).size,8);
  const grants=rows.filter(r=>r.grant).map(r=>r.grant);
  eq(grants.length,4);
  eq(new Set(grants.map(g=>g.test_public_key)).size,1);
  eq(new Set(grants.map(g=>g.payload.authorization_id)).size,4);
  const results=[];
  for (const initial of ['pending','resolved']) {
    for (const [mode,response] of [['reject','changed'],['approve','changed'],['unreachable','changed'],['approve','ack']]) {
      const row = byName.get([initial,mode,response].join('-'));
      assert(row);
      results.push(cell(row,initial,mode,response));
    }
  }
  const [a,b] = results.filter(r=>r.case.endsWith('-ack'));
  eq(a.result_digest,b.result_digest);
  eq([a.changes,b.changes],[1,0]);
  const [c,d] = results.filter(r=>r.case.endsWith('-approve-changed'));
  assert.notEqual(c.result_digest,d.result_digest);
  eq([c.changes,d.changes],[1,0]);
  return results;
}
baseline(load('baseline.log'));
const [a,b]=['A','B'].map(k=>load('matrix-'+k+'.jsonl').map(l=>JSON.parse(l)));
const results=inspect(a);
eq(inspect(b),results);
assert.notEqual(a[1].grant.test_public_key,b[1].grant.test_public_key);
eq(new Set([...a.slice(0,8),...b.slice(0,8)].map(r=>r.run_id)).size,16);

// Local reader consistency tests on copies. No additional Core claims.
const controls = {
  missing_case: m=>m.splice(0,1),
  missing_receipt: m=>m[1].receipts.pop(),
  absent_observer: m=>delete m[2].snapshots.finished,
  premature_change: m=>m[1].snapshots.reviewed.tickets[0][1]='resolved',
  unexpected_call: m=>m[2].attempted.push('extra'),
  wrong_review: m=>m[0].projected[m[0].review_id].decision='approve',
  incorrect_initial_state: m=>m[5].snapshots.start.tickets[0][1]='pending',
  different_result: m=>m[3].receipts[0].payload.result_digest=m[1].receipts[0].payload.result_digest,
  missing_transition: m=>m[1].snapshots.finished.changes=[],
  duplicate_receipt: m=>m[3].receipts.push(m[3].receipts[0]),
  swapped_receipt: m=>m[3].receipts[0].payload=m[7].receipts[0].payload,
  missing_sdk_check: m=>m[3].checks.pop()
};
for (const [name,change] of Object.entries(controls)) {
  const m=structuredClone(a);
  change(m);
  assert.throws(()=>inspect(m),assert.AssertionError,name);
}
console.log(JSON.stringify({status:'PASS',runtime,baseline_scenarios:4,baseline_sdk_checks:22,
  separate_matrix_runs:2,scenarios_per_matrix:8,sdk_checks_per_matrix:44,
  ed25519_authorizations_verified:8,local_inconsistencies_rejected:Object.keys(controls),
  matched_rows:results}, null, 2));
