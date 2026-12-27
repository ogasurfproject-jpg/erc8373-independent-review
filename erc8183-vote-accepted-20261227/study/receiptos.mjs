// All native calls use the published ReceiptOS Verify adapter and its pinned RVR code.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const api = resolve(process.argv[2], 'vendor/receiptos/src/adapters/rvr.mjs');
const { buildRvrEvidence, recompute, descriptor } = await import(pathToFileURL(api).href);

const { expected, observed, logs } = JSON.parse(readFileSync(0, 'utf8'));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const wire = data => Buffer.from(JSON.stringify(data), 'utf8');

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
assert.equal(Object.keys(expected).length, 316);
await check('316 event findings vs frozen call findings',wire(observed),wire(expected),true);
await check('H18 vs T1 revised findings',wire(observed['H18/window']),wire(expected['T1/window']),false);
await check('Legacy H18 vs T1 event projection',wire(logs.oldH18),wire(logs.oldT1),true);
await check('Patched H18 vs T1 event projection',wire(logs.H18),wire(logs.T1),false);
await check('Patched H18 vs X1 event projection',wire(logs.H18),wire(logs.X1),true);
await check('Patched H17 vs X2 event projection',wire(logs.H17),wire(logs.X2),true);
await check('Patched H18 vs X3 event projection',wire(logs.H18),wire(logs.X3),true);
process.stdout.write(JSON.stringify({checks,source:descriptor.sourceCommit,profile:descriptor.profileId}));
