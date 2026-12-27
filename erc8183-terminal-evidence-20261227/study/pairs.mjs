// Independent pairwise comparison of the structured event arrays, without the Python grouping key.
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {isDeepStrictEqual as same} from 'node:util';
const bytes = readFileSync(new URL('inputs/logs.json.gz',import.meta.url));
assert.equal(createHash('sha256').update(bytes).digest('hex'),
  '86b7bb296d0ee0f71ab5026718b6a191ff6995f9049a73a40a59cadd11c10de0');
const archive = JSON.parse(gunzipSync(bytes));
const both = {};
for (const policy of ['window','untilSettlement']) {
  const cases = [];
  for (const [key,group] of Object.entries(archive)) {
    if (!key.startsWith('instrumented/'+policy+'/')) continue;
    for (const [name,trace] of Object.entries(group.records)) {
      if (!/^(H\d+|P\d{3}|T[12])$/.test(name)) continue;
      cases.push({name,trace,anchor:group.anchor,code:group.runtimeKeccak256});
    }
  }
  assert.equal(cases.length,158);
  assert.equal(new Set(cases.map(x=>x.name)).size,158);
  const stats = {pairs:0, sameEvents:0, sameEventsAndBalances:0,
    sameEventsDifferentKind:[], sameEventsAndBalancesDifferentKind:[],
    sameEventsAndBalancesSameKindDifferentTicks:[]};
  for (let i=0;i<cases.length;i++) {
    const a=cases[i];
    for (const b of cases.slice(i+1)) {
      stats.pairs++;
      if (a.code!==b.code || !same(a.anchor,b.anchor) || !same(a.trace.logs,b.trace.logs)) continue;
      stats.sameEvents++;
      const pair=[a.name,b.name].sort((x,y)=>Number(x.slice(1))-Number(y.slice(1)));
      const differentKind=a.trace.outcome[0]!==b.trace.outcome[0];
      if (differentKind) stats.sameEventsDifferentKind.push(pair);
      if (!same(a.trace.balances,b.trace.balances)) continue;
      stats.sameEventsAndBalances++;
      if (differentKind) stats.sameEventsAndBalancesDifferentKind.push(pair);
      else if (a.trace.outcome!==b.trace.outcome) stats.sameEventsAndBalancesSameKindDifferentTicks.push(pair);
    }
  }
  assert.equal(stats.pairs,12403);
  assert.deepEqual(stats.sameEventsAndBalancesDifferentKind,[['H5','H14']]);
  both[policy]=stats;
}
process.stdout.write(JSON.stringify(both,null,2)+'\n');
