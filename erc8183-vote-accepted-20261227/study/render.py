"""Render a self-contained view of the captured evidence. The page does not require JavaScript."""
import html, json
from collections import defaultdict
from build import sha

def render(files):
    pairs=json.loads(files['pairs.json'])['window']
    examples={k:files['examples/instrumented-'+k+'.json'] for k in ['H17','H18','T1','X1','X2','X3']}
    def block(case,action):
        finding=pairs['instrumented'][case]['finding']
        def place(x):
            return 'tx '+str(x[1])+' &middot; log '+str(x[2])
        pos=finding['position']
        label='Yes accepted' if pos else 'No acceptance'
        slot=place(pos) if pos else 'No event on revision'
        cls='ok' if pos else 'off'
        benefit='Provider at tick 97' if pairs['instrumented'][case]['coreOutcome']=='C97' else 'Client at tick 101'
        return f"""<article><header><b>{case}</b><p>{action}</p></header>
        <div><strong>Revision admitted</strong><small>{place(finding['admission'])}</small></div>
        <div><strong>A appointed</strong><small>{place(finding['appointment'])}</small></div>
        <div class="{cls}"><strong>{label}</strong><small>{slot}</small></div>
        <footer><small>Later · 100 test units</small><strong>{benefit}</strong></footer>
        </article>"""
    cards=''.join(block(k,s) for k,s in [('H17','Appoint A, then vote.'),('H18','Vote, then appoint A.'),('T1','Repeat H18, then vote again.')])
    hashes=defaultdict(list)
    for k in ('H18','X1','X3','T1','H17','X2'):
        hashes[sha(examples[k])].append(k)
    rows=[]
    for h,names in hashes.items():
        raw=examples[names[0]].decode()
        rows.append('<details><summary>'+ ' · '.join(names) + ' &nbsp; <code>'+h[:16]+'…</code></summary>'+
                    '<p>SHA-256 of the example JSON</p><code>'+h+'</code><pre>'+html.escape(raw)+'</pre></details>')
    markup="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>When did the vote count? · ERC-8183</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#16363c;background:#f4f7f4;font:17px/1.54 system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:44px 24px}h1,h2{line-height:1.16;letter-spacing:-.032em}
h1{font-size:clamp(33px,5vw,56px);margin:12px 0}h2{font-size:26px;margin:34px 0 10px}
p{max-width:77ch;margin:8px 0 16px}small,.k{font-size:14px;color:#496366}.k{font-weight:700;letter-spacing:.09em}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:22px 0 10px}
article{border:1px solid #c8d7d1;border-radius:12px;background:white;overflow:hidden;display:flex;flex-direction:column}
article>*{padding:12px 18px}article div,article footer{border-top:1px solid #d4ded9}
article header{flex:1 1 auto}article p{font-size:16px;margin:2px 0}b{font-size:23px}
strong,small{display:block}.ok{background:#d8f4e8;color:#0b5a42}.off{background:#ffebe1;color:#883c1e}
.ok small,.off small{color:inherit}.note{font-size:14px;color:#435e63}
details{padding:12px 16px;background:white;border:1px solid #cfdbd9;border-radius:8px;margin:8px 0}
summary{cursor:pointer;font-weight:700}summary:focus-visible{outline:3px solid #1d7463}code,pre{font:14px/1.4 Consolas,monospace;overflow-wrap:anywhere}
pre{white-space:pre-wrap;background:#edf4f3;padding:14px}main>footer{border-top:1px solid #c8d7d1;padding:16px 0;margin-top:26px}
@media(max-width:750px){main{padding:24px 15px}.cards{grid-template-columns:1fr}article div{padding:8px 16px}}
@media print{body{font-size:13px;background:white}main{padding:4px}.cards{grid-template-columns:repeat(3,1fr)}article>*{padding:8px}details{break-inside:avoid}}
</style><main>
<div class="k">ERC-8183 &nbsp; / &nbsp; EVALUATOR STUDY &nbsp; / &nbsp; 27 DEC 2026</div>
<h1>When did the vote count?</h1>
<p>At the end of the same timestamp, A held the same appointment in all three runs. Only two runs recorded a vote on the revision. The extra event makes the order visible before settlement.</p>
<h2>One block, three histories</h2>
<p class="note">Block 13 · tick 90 · window policy · zero-based transaction and block-wide log positions</p>
<section class="cards">CARDS</section>
<p class="note">The headers describe the test calls. The central rows come from evaluator events only. Later transfers were checked separately against core events and token balances.</p>
<h2>What changed in T1?</h2>
<p>Before the patch, H18 and T1 produced the same seven evaluator logs. With the patch, both also show the original vote at tick 85. T1 then adds one fresh <code>VoteAccepted</code> on the revision, after the appointment. The earlier attempt never counted.</p>
<h2>What can silence tell us?</h2>
<p>In H18, A voted too early. In X1, A used the previous scope. In X3, nobody tried to vote on the revision. Their event inputs are byte-for-byte identical. H17 and X2 also match because repeating an accepted vote adds no event.</p>
<p class="note">Expand a group to see the exact shared input and its SHA-256. Each file contains only deployment assumptions and projected evaluator logs through tick 90. Transaction and block hashes are excluded.</p>
ROWS
<footer><strong>316 of 316 revised-round findings matched the call record.</strong>
<small>Local Anvil · two waiting policies · 328 runs including controls · pinned evaluator and complete logs assumed. A later conflict can still prevent settlement.</small></footer>
</main></html>
"""
    return markup.replace('CARDS',cards).replace('ROWS','\n'.join(rows)).encode()
