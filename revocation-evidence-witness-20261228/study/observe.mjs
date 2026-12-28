// Small, independent reader for the five public phone samples and labelled controls.
// Reads the signed bytes directly. No imports from the upstream Python evaluator.
import assert from 'node:assert/strict';
import {createHash,createPublicKey,verify} from 'node:crypto';
import {existsSync,readFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const bytes=x=>Buffer.from(x.trim(),'base64url');
const sha=x=>createHash('sha256').update(x).digest();
const hash=x=>sha(x).toString('hex');
const instant=x=>{const t=Date.parse(x);assert(Number.isFinite(t));return t;};
const single=xs=>{assert.equal(xs.length,1);return xs[0];};
const zero='0'.repeat(64);
function ec(s) {
  const k=createPublicKey({key:bytes(s),type:'spki',format:'der'});
  assert.equal(k.asymmetricKeyType,'ec');
  assert.equal(k.asymmetricKeyDetails.namedCurve,'prime256v1');
  return k;
}
function pub(s) {
  if(s===null) return null;
  const x=bytes(s);
  if(x.length!==32 || x.toString('base64url')!==s.trim().replace(/=+$/,'')) return null;
  return createPublicKey({key:{kty:'OKP',crv:'Ed25519',x:x.toString('base64url')},format:'jwk'});
}

function statementCheck(run,log,rev,msg,principal) {
  if(!msg) return 'unsigned';
  const event=msg.b, decl=JSON.parse(event.statement);
  const auth=bytes(event.authenticator_data), client=bytes(event.client_data_json);
  const body=JSON.parse(client);
  assert.equal(decl.v,'umbrella-revocation/1');
  assert.equal(decl.scope,'all');
  assert.equal(decl.agent,run.agent);
  assert(log.some(({b})=>b.seq<rev.b.seq && b.agent===run.agent && b.rule==='installed'
    && b.action.target===decl.manifest_hash));
  assert.equal(body.type,'webauthn.get');
  assert.equal(body.challenge,sha(event.statement).toString('base64url'));
  assert(auth.subarray(0,32).equals(sha(run.rp_id)));
  assert.equal(auth[32]&5,5);
  assert(verify('sha256',Buffer.concat([auth,sha(client)]),ec(event.public_key),bytes(event.signature)));
  if(!bytes(event.public_key).equals(bytes(principal))) return 'different_signer';
  assert.equal(decl.receipt_hash,rev.id);
  assert.equal(decl.receipt_seq,String(rev.b.seq));
  return decl.revoked_at===rev.b.time?'bound':'statement_time_mismatch';
}

export function observe(folder,pin) {
  const read=n=>readFileSync(join(folder,n),'utf8');
  const run=JSON.parse(read('run.json'));
  const phoneText=read('receipt-public-key.txt');
  const phone=ec(phoneText);
  const logText=read('receipts.jsonl');
  assert(logText.endsWith('\n') && !logText.includes('\r'));
  let prev=zero;
  const log=logText.slice(0,-1).split('\n').map((line,i)=>{
    const outer=JSON.parse(line);
    assert(verify('sha256',Buffer.from(outer.body),phone,bytes(outer.sig)));
    const b=JSON.parse(outer.body);
    assert.equal(b.alg,'ecdsa-p256-sha256');
    assert.equal(b.seq,i+1);
    assert.equal(b.key,hash(bytes(phoneText)).slice(0,32));
    assert.equal(b.prev,prev);
    prev=hash(line);
    return {b,id:prev};
  });
  const rev=single(log.filter(({b})=>b.agent===run.agent && b.action?.kind==='manifest' && b.rule==='revoked'));
  const signed=log.filter(({b})=>b.rule==='revocation-signed' && b.ref===rev.b.seq);
  assert(signed.length<=1);
  const statement=statementCheck(run,log,rev,signed[0],read('principal-passkey.txt'));
  const denied_new=[],denied_open=[];
  for(const {b} of log.slice(rev.b.seq)) {
    if(!['net','tool'].includes(b.action?.kind)) continue;
    assert.equal(b.agent,run.agent);
    assert.equal(b.decision,'deny');
    assert.equal(b.rule,'revoked');
    assert(instant(b.time)>instant(rev.b.time)+1000*run.clock_skew_seconds);
    const open=b.action.kind==='tool' && b.action.target.split(' ')[1]==='send_input';
    (open?denied_open:denied_new).push(b.seq);
  }
  const snapshot=JSON.parse(read('witness.json'));
  prev=zero;
  const rows=snapshot.rows.map(({line},i)=>{
    const r=JSON.parse(line);
    assert.equal(r.n,i+1);
    assert.equal(r.prev,prev);
    assert(['heartbeat','effect','anchor'].includes(r.kind));
    prev=hash(line);
    return r;
  });
  if(snapshot.head) {
    assert.equal(snapshot.head.n,rows.length);
    assert.equal(snapshot.head.hash,prev);
  }
  const receipt=signed[0]??rev;
  const anchor=single(rows.filter(x=>x.kind==='anchor' && x.ref===receipt.id));
  const threshold=Math.max(instant(rev.b.time)+1000*run.clock_skew_seconds,instant(anchor.t));
  const later_rows=rows.filter(x=>x.kind==='effect' && x.agent===run.witness_agent &&
    x.n>anchor.n && instant(x.t)>threshold).map(x=>x.n);

  const has_head=existsSync(join(folder,'witness-head.json'));
  const suppliedKey=pub(pin);
  const bundle=existsSync(join(folder,'witness-public-key.txt'))?read('witness-public-key.txt'):null;
  const inside=pub(bundle);
  const witness={has_head,supplied:pin===null?'absent':suppliedKey?'well_formed':'malformed',
    same_key:inside && suppliedKey?bytes(pin).equals(bytes(bundle)):null,
    bundled_verifies:null,pin_verifies:null,bound_snapshot:null};
  if(has_head) {
    const envelope=JSON.parse(read('witness-head.json'));
    const verifyWith=key=>key?verify(null,Buffer.from(envelope.body),key,bytes(envelope.sig)):null;
    witness.bundled_verifies=verifyWith(inside);
    witness.pin_verifies=verifyWith(suppliedKey);
    const h=JSON.parse(envelope.body);
    // Only a head over the exact end of one of these sample snapshots qualifies.
    witness.bound_snapshot=Object.keys(h).sort().join(',')==='hash,n,t,v'
      && h.v==='umbrella-witness-head/1' && h.n===rows.length && h.hash===prev
      && instant(h.t)>=instant(rows.at(-1).t);
  }
  return {statement,phone_valid:true,phone_verified:log.length,passkey_signatures:signed.length,
    revoked_seq:rev.b.seq,anchor_row:anchor.n,denied_new,denied_open,later_rows,witness};
}

if(resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  const requests=JSON.parse(readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(requests.map(x=>observe(x.folder,x.pin)))+'\n');
}
