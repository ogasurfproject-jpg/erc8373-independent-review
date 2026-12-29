// Offline integration test for Judge Protocol #35. No wallet, RPC or payment service.
import { strict as assert } from 'node:assert';
import { pathToFileURL } from 'node:url';
import { resolve, join } from 'node:path';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { execFileSync } from 'node:child_process';

const root = resolve(process.argv[2] || '.');
const source = 'c5640848bc48b12106c07ac2f2cca6b0f98f461c';
const git = (...args) => execFileSync('git', args, {cwd:root, encoding:'utf8'}).trim();
assert.equal(git('rev-parse','HEAD'), source);
assert.equal(git('status','--porcelain','--untracked-files=no'), '');
const load = p => import(pathToFileURL(join(root,p)).href);
const old = {now:Date.now, fetch:globalThis.fetch, log:console.log};
const tmp = mkdtempSync(join(tmpdir(), 'judge35-local-'));
process.env.EVIDENCE_DIR = tmp;
const blocked = () => { throw Error('Network access disabled for this replay'); };
globalThis.fetch = blocked;
console.log = () => {};
try {
  const {mockChain,CRITERIA,TEXT,blockTime} = await load('judge-service/test/helpers/mock-chain.js');
  const {judgeNow,jobStatus,rulingPrecheck} = await load('judge-service/src/judge-now.js');
  const {synthJob} = await load('web/test/helpers/synth.mjs');
  const {fakeChain} = await load('web/test/helpers/fake-chain.mjs');
  const {CFG,verifyJob,outcome} = await load('web/app.js');
  const {present} = await load('web/present.js');
  assert.equal(CFG.network,'arc-testnet');
  assert.ok(CFG.judgeApi);
  const T = Number(blockTime(64_000_000n));
  let id=971000;
  const fixtures = (seconds, wallBehind=0) => {
    id++;
    const jobId = id;
    const expires = T + seconds;
    Date.now = () => (T - wallBehind) * 1000;
    const m = mockChain({jobs:[{id, expiredAt:BigInt(expires), criteria:CRITERIA, content:TEXT}]});
    const counts = {signs:0, writes:0};
    const {signerAccount,relayerWallet}=m.clients;
    const clients={...m.clients,
      signerAccount:{...signerAccount,signTypedData: async q=>{
        counts.signs++; return signerAccount.signTypedData(q);
      }},
      relayerWallet:{...relayerWallet,writeContract: async q=>{
        counts.writes++; return relayerWallet.writeContract(q);
      }},
    };
    return {jobId,expires,clients,counts};
  };
  async function compare(seconds,wallBehind=0) {
    const {jobId,expires,clients,counts} = fixtures(seconds,wallBehind);
    const jobs=await synthJob({id:jobId,criteria:CRITERIA,content:TEXT,status:'Submitted',
      expiredAt:expires,noVerdict:true});
    globalThis.fetch=fakeChain({extraJobs:jobs}).fetch;
    let view;
    try { view=await verifyJob(jobId); } finally { globalThis.fetch=blocked; }
    assert.equal(view.job.status,'Submitted');
    assert.equal(view.job.expiredAt,expires);
    assert.equal(view.job.evaluator.toLowerCase(),CFG.judge.toLowerCase());
    const ui=present(view);
    const req={jobId:String(jobId)};
    const status=await jobStatus(req,{clients});
    const pre=await rulingPrecheck(req,{clients});
    const result=await judgeNow(req,{clients});
    const effective=Math.min(seconds,seconds+wallBehind);
    const start=effective>60;
    assert.equal(status.body.result,start?'pending':'expired');
    assert.equal(pre?.body.result ?? 'ready',start?'ready':'expired');
    assert.equal(result.body.result,start?'judged':'expired');
    assert.equal(counts.signs,Number(start));
    assert.equal(counts.writes,Number(start));
    if (!start) assert.equal(result.body.status,'Submitted');
    if (seconds+wallBehind<=0) assert.equal(ui.canRequestRuling,false);
    if (start) assert.equal(ui.canRequestRuling,true);
    return {secondsLeftChain:seconds,secondsLeftBrowser:seconds+wallBehind,
      page:outcome(view),offersRequest:ui.canRequestRuling,
      status:status.body.result,precheck:pre?.body.result??'ready',judgeNow:result.body.result,
      ...counts,offeredButDeclined:ui.canRequestRuling&&!start};
  }
  const aligned=[];
  for(let seconds=65;seconds>=-5;seconds--) aligned.push(await compare(seconds));
  const clocks=[];
  for(const [left,offset] of [[59,5],[61,-5],[0,5],[1,-5],[66,-4],[70,4]]) {
    clocks.push(await compare(left,offset));
  }
  const settlement=[];
  for(const seconds of [61,60,31,30,29,1,0,-1]) {
    // Start with ample time and advance the local clock between preparation and signing.
    const {jobId,expires,clients,counts}=fixtures(120);
    let ready=0;
    const response=await judgeNow({jobId:String(jobId)},{clients,beforeSettle:async ()=>{
      ready++;
      Date.now=()=>(expires-seconds)*1000;
      return {ok:true};
    }});
    assert.equal(ready,1);
    const allowed=seconds>30;
    assert.equal(response.body.result,allowed?'judged':'expired');
    assert.equal(counts.signs,Number(allowed));
    assert.equal(counts.writes,Number(allowed));
    settlement.push({secondsLeftAtFinalCheck:seconds,judgeNow:response.body.result,...counts});
  }
  const mismatch=aligned.filter(row=>row.offeredButDeclined).map(row=>row.secondsLeftChain);
  const report={source,network:'synthetic Arc testnet fixtures',aligned,
    offeredButDeclinedSeconds:mismatch,clocks,settlement};
  process.stdout.write(JSON.stringify(report,null,2)+'\n');
  // Optional review criterion. A page should not offer requests the time gate will decline.
  if(process.argv.includes('--require-alignment') && mismatch.length) {
    process.stderr.write('UI / service disagreement in '+mismatch.length+' aligned whole-second samples.\n');
    process.exitCode=1;
  }
} finally {
  Date.now=old.now;
  globalThis.fetch=old.fetch;
  console.log=old.log;
  rmSync(tmp,{recursive:true,force:true});
}
