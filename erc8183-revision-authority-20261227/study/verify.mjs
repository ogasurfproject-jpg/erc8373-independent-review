// All native calls use the published ReceiptOS Verify adapter and its pinned RVR code.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { buildRvrEvidence, recompute, descriptor } from './vendor/receiptos/src/adapters/rvr.mjs';

const { expected, observed, original, revised } = JSON.parse(readFileSync(0, 'utf8'));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const wire = data => Buffer.from(JSON.stringify(data), 'utf8');
const trace = (id, data=observed) => wire(data[id + '/window']);
const checks = [];
async function check(label, data, target, positive) {
    const expected = hash(target);
    const candidate = await buildRvrEvidence(data.toString('base64'), expected);
    const a = await recompute(candidate);
    assert.equal(a.recomputationStatus, 'REPRODUCED', label);
    assert.equal(a.semanticOutcome, positive ? 'VERIFIED' : 'REFUTED', label);
    assert.equal(a.expectedDigest, expected);
    assert.equal(a.observedArtifactDigest, hash(data));
    assert.deepEqual(a.nativeCanonicalResult, a.savedCanonicalResult);
    assert.equal(a.provenance.sourceCommit, descriptor.sourceCommit);
    checks.push({
        label, bytes: data.length, observedSHA256: hash(data), expectedSHA256: expected,
        outcome: a.semanticOutcome, replay: a.recomputationStatus,
        canonicalResultDigest: a.nativeResult.canonicalResultDigest,
        profileDigest: a.provenance.verificationProfileDigest
    });
}
const d0 = Buffer.from(original), d1 = Buffer.from(revised);
assert.equal(d0.length, d1.length);
assert.equal([...d0].filter((x,i)=>x!==d1[i]).length, 1);
await check('D0 / original pin', d0, d0, true);
await check('D1 / original pin', d1, d0, false);
await check('D1 / revision pin', d1, d1, true);
await check('H17 EVM / H17 Python', trace('H17'), trace('H17', expected), true);
await check('H18 EVM / H18 Python', trace('H18'), trace('H18', expected), true);
await check('H18 EVM / H17 Python', trace('H18'), trace('H17', expected), false);
await check('All EVM steps / Python predictions', wire(observed), wire(expected), true);
process.stdout.write(JSON.stringify({profile:descriptor.profileId, adapterSource:descriptor.sourceCommit, checks}));
