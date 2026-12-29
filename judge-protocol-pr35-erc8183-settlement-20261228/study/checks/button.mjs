// Node DOM unit test. No running site, wallet or outside network.
import { strict as assert } from 'node:assert';
import { readFileSync, mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { tmpdir } from 'node:os';
import { execFileSync } from 'node:child_process';
const root=resolve(process.argv[2]||'.');
const {JSDOM}=createRequire(join(resolve(process.argv[3]||'.'),'package.json'))('jsdom');
assert.equal(execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim(),
  'c5640848bc48b12106c07ac2f2cca6b0f98f461c');
assert.equal(execFileSync('git',['status','--porcelain','--untracked-files=no'],{cwd:root,encoding:'utf8'}).trim(),'');
const load = file => import(pathToFileURL(join(root,file)).href);
const pause = () => new Promise(r=>setImmediate(r));
async function until(f){
  for(let n=0;n<2000;n++) { if(f()) return; await pause(); }
  throw Error('DOM did not reach expected state');
}
const old = {fetch:globalThis.fetch, now:Date.now, log:console.log};
const tmp=mkdtempSync(join(tmpdir(),'j35-dom-'));
process.env.EVIDENCE_DIR=tmp;
const dom = new JSDOM(readFileSync(join(root,'web/index.html'),'utf8'), {url:'http://localhost/'});
globalThis.document=dom.window.document;
globalThis.location=dom.window.location;
globalThis.window=dom.window;
const $ = q => document.querySelector(q);
const results=[];
console.log=()=>{};
try {
  globalThis.fetch=()=>{throw Error('No network');};
  const {mockChain,CRITERIA,TEXT,blockTime}=await load('judge-service/test/helpers/mock-chain.js');
  const {createJudgeHandler}=await load('judge-service/api/judge.js');
  const {fakeChain}=await load('web/test/helpers/fake-chain.mjs');
  const {synthJob}=await load('web/test/helpers/synth.mjs');
  const {CFG}=await load('web/app.js');
  const T=Number(blockTime(64_000_000n));
  Date.now=()=>T*1000;
  const jobs={}, services=new Map(), received=[];
  for(const seconds of [61,60,31,30,1,0,-1]){
    const id=983010+seconds, expiredAt=T+seconds;
    Object.assign(jobs,await synthJob({id,criteria:CRITERIA,content:TEXT,noVerdict:true,status:'Submitted',expiredAt}));
    services.set(id,mockChain({jobs:[{id,expiredAt:BigInt(expiredAt),content:TEXT,criteria:CRITERIA}]}));
  }
  const fake=fakeChain({extraJobs:jobs});
  // Call the PR's handler in process. GET is our comparison probe, independent of the page.
  async function dispatch(id, method, rawBody) {
    const m=services.get(id);
    const handler=createJudgeHandler({clients:m.clients});
    const res={setHeader(){}, status(n){this.code=n;return this;}, json(x){this.payload=x;}};
    await handler({method,headers:{},query:{jobId:String(id)},body:rawBody},res);
    assert.equal(res.code,200);
    return res.payload;
  }
  globalThis.fetch=async(url,opts)=>{
    if(String(url)===CFG.judgeApi+'/api/judge'){
      const input=JSON.parse(opts.body);
      const m=services.get(Number(input.jobId));
      assert.equal(opts.method,'POST');
      const r=await dispatch(Number(input.jobId),opts.method,opts.body);
      received.push({jobId:Number(input.jobId),result:r.result,writes:m.calls.writeContract.length});
      return {json:async()=>r,status:200};
    }
    return fake.fetch(url,opts);
  };
  await load('web/main.js');
  for(const seconds of [61,60,31,30,1,0,-1]){
    const id=983010+seconds;
    $('#jobInput').value=String(id);
    $('#goBtn').click();
    await until(()=>!$('#goBtn').disabled);
    const button=$('#result button');
    const status=await dispatch(id,'GET');
    assert.equal(status.status,'Submitted');
    assert.equal(status.result,seconds>60?'pending':'expired');
    const row={seconds,button:button?.textContent??null,getResult:status.result,status:status.status};
    if(seconds<=0) {
      assert.equal(button,null);
      assert.match($('#result').textContent,/claimRefund/);
      row.refundText=true;
    } else {
      assert.equal(button?.textContent,'Ask the judge to rule now');
      if(seconds<=60){
        const count=received.length;
        button.click();
        await until(()=>received.length===count+1 && !button.disabled);
        assert.deepEqual(received.at(-1),{jobId:id,result:'expired',writes:0});
        assert.match($('#result').textContent,/too close/);
        row.answer=received.at(-1);
        row.stillEnabled=button.isConnected&&!button.disabled;
        assert.equal(row.stillEnabled,true);
      }
    }
    results.push(row);
  }
  process.stdout.write(JSON.stringify(results,null,2)+'\n');
} finally {
  dom.window.close();
  Date.now=old.now; globalThis.fetch=old.fetch; console.log=old.log;
  rmSync(tmp,{recursive:true,force:true});
}
