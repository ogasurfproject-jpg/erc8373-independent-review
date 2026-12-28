// Local fixture reader for Agent Link 1.3.0. Receives a matrix on stdin.
import {readFileSync, lstatSync} from 'node:fs';
import {createHash, createPublicKey, verify} from 'node:crypto';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
function insist(ok, tag='shape') {
  if (!ok) throw new Error(tag);
}
function bytes(str, n) {
  const raw = Buffer.from(str, 'base64url');
  insist(raw.length === n && str === raw.toString('base64url'));
  return raw;
}
function fields(obj, spec) {
  insist(obj !== null && typeof obj === 'object' && !Array.isArray(obj));
  insist(JSON.stringify(Object.keys(obj).sort()) === JSON.stringify(spec.split(' ').sort()));
}
const schema = {
  intent:  ['stop48','service job','caller'],
  noticed: ['noticed48','job claim stop','provider'],
  claim:   ['claim48','job','provider'],
  offer:   ['publish48','label limit listed peer until','provider'],
  call:    ['call48','service text','caller'],
  answer:  ['answer48','claim job text','provider'],
  confirm: ['confirm48','answer job decision','caller']
};
function inspect(path,code) {
  const st = lstatSync(path);
  insist(st.isFile() && st.nlink === 1 && st.size <= 16384);
  const raw = readFileSync(path);
  const receipt = JSON.parse(raw.toString('utf8'));
  // Round-trip the pinned compact export. A duplicate name cannot survive this check.
  insist(raw.equals(Buffer.from(JSON.stringify(receipt)+'\n')));
  const stop = Object.hasOwn(receipt,'format');
  const slots = stop ? ['claim','intent','noticed'] : ['offer','call','claim','answer','confirm'];
  fields(receipt,slots.join(' ') + (stop ? ' format' : ''));
  if (stop) insist(receipt.format === 'AgentLink/Stop/1');
  const ids = {}, actor = {}, data = {};
  for (const name of slots) {
    const e = receipt[name];
    fields(e,'sig p');
    const [kind, more, role] = schema[name];
    const p = data[name] = e.p;
    fields(p,'kind at aud key nonce '+more);
    insist(p.kind === kind && p.aud === 'https://agent-link-open.agentlink-lab.workers.dev');
    insist(p.at === 1798386604 && typeof p.nonce === 'string' && /^[a-f0-9]{32}$/.test(p.nonce));
    actor[role] ??= p.key;
    insist(actor[role] === p.key);
    bytes(p.key,32);
    const publicKey = createPublicKey({format:'jwk',key:{kty:'OKP',crv:'Ed25519',x:p.key}});
    const signed = Buffer.from('AgentLink/Federation/3.7\n'+JSON.stringify(p,Object.keys(p).sort()));
    insist(verify(null,signed,publicKey,bytes(e.sig,64)),'signature');
    ids[name] = hash(signed);
  }
  insist(actor.caller !== actor.provider);
  const service = ids.offer ?? data.intent.service;
  const job = ids.call ?? data.intent.job;
  for (const ref of [service,job]) insist(typeof ref === 'string' && /^[0-9a-f]{64}$/.test(ref));
  const anchors = {job,service,stop:ids.intent,answer:ids.answer,claim:ids.claim};
  for (const p of Object.values(data)) {
    for (const id in anchors) if (Object.hasOwn(p,id)) insist(p[id] === anchors[id]);
  }
  let ending;
  if (stop) {
    insist(data.noticed.at >= Math.max(data.claim.at,data.intent.at));
    ending = 'provider_saw_stop';
  } else {
    const {offer,call,answer,confirm} = data;
    insist(offer.peer===actor.caller && offer.limit===1 && offer.listed===0);
    insist(offer.label==='sealed49-bytes' && offer.until===offer.at+240);
    let last = offer.at;
    for (const slot of slots) {
      insist(last <= data[slot].at && data[slot].at < offer.until);
      last = data[slot].at;
    }
    insist(call.text.startsWith('AL49:') && answer.text.startsWith('AL49:'));
    bytes(call.text.slice(5),64);
    bytes(answer.text.slice(5),56);
    insist(['accept','dispute'].includes(confirm.decision));
    ending = confirm.decision==='accept' ? 'caller_accepted' : 'caller_disputed';
  }
  const request = ['AgentLink/Stop/1',actor.caller,actor.provider,service,job];
  insist(hash(JSON.stringify(request)) === code, 'request_code');
  return {ending, refs:Object.values(ids)};
}
function read({code,files}) {
  try {
    insist([1,2].includes(files.length));
    const entries = files.map(f => inspect(f,code));
    const references = [...new Set(entries.flatMap(row => row.refs))].sort();
    const unique = entries.every(row => row.ending === entries[0].ending);
    return {exit:0,reading:{references, distinct_records:references.length, verified:unique,
      review:!unique, signaturesVerified:true, outcome:unique ? entries[0].ending : 'conflict',
      authorization:'none', inference:'unchecked', execution:'unknown', billing:'unknown'}};
  } catch(err) {
    if (!['signature','request_code','shape'].includes(err.message)) throw err;
    return {exit:1, reading:null, reason:err.message};
  }
}
const batch = JSON.parse(readFileSync(0,'utf8'));
const answers = Object.fromEntries(Object.entries(batch).map(([id, row]) => [id,read(row)]));
process.stdout.write(JSON.stringify(answers));
