// Expected results fixed before the observer was implemented.
import assert from 'node:assert/strict';
import { join } from 'node:path';
import { readFileSync } from 'node:fs';
import { observe } from './observe.mjs';

const u = join(process.argv[2],'umbrella');
const key = name => readFileSync(join(u,name),'utf8').trim();
const expected = [
  ['r0-signed-and-enforced','bound',[]],
  ['r1-unsigned','unsigned',[]],
  ['r1b-signed-by-another-passkey','different_signer',[]],
  ['r4-backdated-statement','statement_time_mismatch',[]],
  ['r5-effect-after-revocation','bound',[4]]
];
for (const [folder,state,later] of expected) {
  const dir=join(u,'samples',folder);
  const matching=observe(dir,key('samples/witness-public-key.txt'));
  const omitted=observe(dir,null);
  const different=observe(dir,key('altru-witness-public-key.txt'));
  for(const r of [matching,omitted,different]) {
    assert.equal(r.statement,state,folder);
    assert.equal(r.phone_verified,8);
    assert.deepEqual(r.denied_new,[6,7]);
    assert.deepEqual(r.denied_open,[8]);
    assert.equal(r.anchor_row,3);
    assert.deepEqual(r.later_rows,later);
    assert.equal(r.witness.bundled_verifies,true);
    assert.equal(r.witness.bound_snapshot,true);
  }
  assert.deepEqual([matching,omitted,different].map(r=>r.witness.pin_verifies),[true,null,false]);
  assert.deepEqual([matching,omitted,different].map(r=>r.witness.same_key),[true,null,false]);
}
console.log('5 fixed samples x 3 witness choices passed');
