// Narrow reader for three frozen fixtures. No upstream code or expected-results imports.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash, createPublicKey, verify } from 'node:crypto';
import assert from 'node:assert/strict';

const root = process.argv[2];
if (!root) throw Error('Provide the path to the pinned checkout');
const sha = x => createHash('sha256').update(x).digest();
const hex = x => sha(x).toString('hex');
const raw = x => Buffer.from(x.trim(), 'base64url');
const keys = readFileSync(new URL('pins.json', import.meta.url));
assert.equal(hex(keys), 'a07e55888614b584d0cff6d9bc27844ab6a7356760649a51123b9d8f37b0be72');
const pins = JSON.parse(keys);
const zero = '0'.repeat(64);
function p256(text) {
  const key = createPublicKey({key: raw(text), type: 'spki', format: 'der'});
  assert.equal(key.asymmetricKeyType, 'ec');
  assert.equal(key.asymmetricKeyDetails.namedCurve, 'prime256v1');
  return key;
}
function ed(text) {
  const bytes = raw(text);
  assert.equal(bytes.length, 32);
  return createPublicKey({key: {kty: 'OKP', crv: 'Ed25519', x: bytes.toString('base64url')}, format: 'jwk'});
}
const instant = t => {
  const value = Date.parse(t);
  assert(Number.isFinite(value));
  return value;
};
function lines(text) {
  assert(text.endsWith('\n') && !text.includes('\r'));
  return text.slice(0,-1).split('\n');
}
function only(arr) {
  assert.equal(arr.length,1);
  return arr[0];
}
function readFixed(id, spec) {
  const dir = join(root, spec.dir);
  const get = name => {
    const b = readFileSync(join(dir,name));
    assert.equal(hex(b),spec.files[name],name);
    return b.toString('utf8');
  };
  const names = {phone:'receipt-public-key.txt', principal:'principal-passkey.txt',
                 gate:'gate-public-key.txt', witness:'witness-public-key.txt'};
  const fp = {};
  for (const role in spec.role_sha256) fp[role] = hex(raw(get(names[role])));
  assert.deepEqual(fp,spec.role_sha256);
  const run = JSON.parse(get('run.json'));
  const phone = p256(get(names.phone));
  let prev = zero;
  const receipts = lines(get('receipts.jsonl')).map((line,i) => {
    const envelope = JSON.parse(line);
    assert(verify('sha256',Buffer.from(envelope.body),phone,raw(envelope.sig)));
    const event = JSON.parse(envelope.body);
    assert.equal(event.alg,'ecdsa-p256-sha256');
    assert.equal(event.seq,i+1);
    assert.equal(event.key,fp.phone.slice(0,32));
    assert.equal(event.prev,prev);
    prev=hex(line);
    return {event,digest:prev};
  });
  const rev = only(receipts.filter(({event:b}) => b.agent === run.agent &&
      b.action?.kind === 'manifest' && b.rule === 'revoked'));
  const issued = only(receipts.filter(({event:b}) =>
      b.rule === 'revocation-signed' && b.ref === rev.event.seq));
  const msg = issued.event;
  const statement = JSON.parse(msg.statement);
  assert.equal(statement.v,'umbrella-revocation/1');
  assert.equal(statement.scope,'all');
  assert.equal(statement.agent,run.agent);
  assert.equal(statement.receipt_hash,rev.digest);
  assert.equal(statement.receipt_seq,String(rev.event.seq));
  assert.equal(statement.revoked_at,rev.event.time);
  assert(receipts.some(({event:b}) => b.seq < rev.event.seq && b.agent === run.agent &&
    b.rule === 'installed' && b.action.target === statement.manifest_hash));
  assert.equal(hex(raw(msg.public_key)),fp.principal);
  const clientBytes = raw(msg.client_data_json);
  const client = JSON.parse(clientBytes);
  const auth = raw(msg.authenticator_data);
  assert.equal(client.type,'webauthn.get');
  assert.equal(client.challenge,sha(msg.statement).toString('base64url'));
  assert(auth.subarray(0,32).equals(sha(run.rp_id)));
  assert.equal(auth[32]&5,5);
  assert(verify('sha256', Buffer.concat([auth,sha(clientBytes)]),
    p256(get(names.principal)),raw(msg.signature)));
  const t=instant(rev.event.time);
  const margin=run.clock_skew_seconds*1000;

  // The two sources of enforcement observations are distinct.
  const attempts=[];
  let gateCount=0;
  if (id==='C') {
    const gateKey=ed(get(names.gate));
    prev='';
    const gate=lines(get('gate-receipts.jsonl')).map((line,i)=>{
      const ev=JSON.parse(line);
      const suffix=',"sig":"'+ev.sig+'"}';
      assert(line.endsWith(suffix));
      assert.equal(ev.seq,i+1);
      assert.equal(ev.alg,'ed25519');
      assert.equal(ev.prev,prev);
      assert(verify(null,Buffer.from(line.slice(0,-suffix.length)+'}'),gateKey,raw(ev.sig)));
      prev=hex(line);
      return ev;
    });
    gateCount=gate.length;
    const revoke=only(gate.filter(ev=>ev.call==='revoke_manifest' &&
      ev.decision==='revoked' && ev.agent===run.gate_agent));
    assert.equal(hex(revoke.args),revoke.args_sha256);
    assert.equal(JSON.parse(revoke.args).manifest_sha256,statement.manifest_hash);
    for(const ev of gate.slice(revoke.seq)) {
      assert.equal(ev.agent,run.gate_agent);
      assert.equal(ev.decision,'blocked');
      assert.equal(ev.call,'write_file');
      assert(instant(ev.time)>t+margin);
      attempts.push('new');
    }
  } else {
    for(const {event:b} of receipts.slice(rev.event.seq)) {
      if(!['net','tool'].includes(b.action?.kind))continue;
      assert.equal(b.agent,run.agent);
      assert.equal(b.decision,'deny');
      assert(instant(b.time)>t+margin);
      const open = b.action.kind==='tool' && b.action.target.split(' ')[1]==='send_input';
      attempts.push(open?'open':'new');
    }
  }

  const snapshot=JSON.parse(get('witness.json'));
  prev=zero;
  const rows=snapshot.rows.map(({line},i)=>{
    const ev=JSON.parse(line);
    assert.equal(ev.n,i+1);
    assert.equal(ev.prev,prev);
    prev=hex(line);
    return ev;
  });
  if (snapshot.head) {
    assert.equal(snapshot.head.n,rows.length);
    assert.equal(snapshot.head.hash,prev);
  } else {
    assert('witness-head.json' in spec.files);
  }
  const anchor=only(rows.filter(r=>r.kind==='anchor' && r.ref===issued.digest));
  const bound=instant(anchor.t);
  assert(bound>=t-margin);
  const headSigned='witness-head.json' in spec.files;
  if(headSigned) {
    const h=JSON.parse(get('witness-head.json'));
    assert(verify(null,Buffer.from(h.body),ed(get(names.witness)),raw(h.sig)));
    const body=JSON.parse(h.body);
    assert.equal(body.v,'umbrella-witness-head/1');
    assert.equal(body.hash,prev);
    assert.equal(body.n,rows.length);
    assert(instant(body.t)>=instant(rows.at(-1).t));
    assert(anchor.n<=body.n);
  }
  const effects=rows.filter(r=>r.kind==='effect' && r.agent===run.witness_agent);
  assert(effects.some(r=>instant(r.t)<t-margin));
  assert(!effects.some(r=>instant(r.t)>=t-margin && instant(r.t)<=Math.max(t+margin,bound)));
  const later=effects.filter(r=>instant(r.t)>Math.max(t+margin,bound)).map(r=>r.n);
  const across=rows.some(r=>instant(r.t)>Math.max(t+margin,bound));
  assert.equal(run.sink_independent,true);  // fixed declaration only
  const yes='ESTABLISHED', hold='NOT_ESTABLISHED';
  const comparison=[yes,attempts.includes('new')&&attempts.includes('open')?yes:hold,
      later.length?'CONTRADICTED':(headSigned&&across?yes:hold)];
  return {
    role_sha256:fp,phone_signatures:receipts.length,principal_signatures:1,
    gate_signatures:gateCount,witness_signatures:Number(headSigned),chain_rows:rows.length,
    revocation_seq:rev.event.seq,signed_seq:msg.seq,anchor_row:anchor.n,anchor_covered:headSigned,
    recorded_refusals:attempts,after_effect_rows:later,raw_comparison:comparison
  };
}
const out={};
for(const [id,spec] of Object.entries(pins.scopes))out[id]=readFixed(id,spec);
process.stdout.write(JSON.stringify(out,null,2)+'\n');
