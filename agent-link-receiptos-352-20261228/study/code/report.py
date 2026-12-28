"""Build an offline, script-free reader from the captured measurements."""
from pathlib import Path
import sys,json,base64
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import ROOT,need

def read(key): return json.loads((ROOT/'results'/(key+'.json')).read_bytes())

def render():
    data,ext,site=map(read,['cases','sidecar','receiptos'])
    def hashes(code):
        ref=ext['only_'+code][0]
        digest=ext['sidecars'][code]['referenceViewSha256']
        return '<small>Unique signed reference</small><code>'+ref+'</code><small>Reference view SHA-256</small><code>'+digest+'</code>'
    rows=[
        ('Does the released summary match?','Both files produce the same conflict report.'),
        ('Does the signed reference set match?','Six references match. The seventh records the opposite caller decision.'),
        ('Does reversing the input order preserve the set?','The same seven references survive the reversal from SA to AS.'),
        ('Can the first receipt answer a different question?','Only the requested scope changed. The summary still matches, but the signed bundle covers a different claim.')]
    pills=''
    for i,(title,desc) in enumerate(rows):
        v=site[i]
        css='pass' if v['overall']=='VERIFIED' else 'diff'
        base='packets/'+v['id']+'/'
        pills+=f'''<details{" open" if i==1 else ""}><summary><span class="tag {css}">{v["overall"]}</span>{i+1}. {title}</summary>
        <p>{desc}</p><p class="mono">RVR {v["native"]} / {v["replay"]} &nbsp; вЂў &nbsp; Semantic ABI {v["compatibility"]}</p>
        <p><a href="{base}request.json" download>Request JSON в†“</a> В· <a href="{base}bundle.json" download>Signed bundle в†“</a></p></details>'''
    keys=['S','A','D','SS','AA','DD','SA','AS','SD','DS','AD','DA']
    labels={frozenset([p['a'],p['b']]):p['same'] for p in data['pairs']}
    matrix='<tr><th></th>'+''.join('<th>'+k+'</th>' for k in keys)+'</tr>'
    counts=[0,0,0]
    for i,k in enumerate(keys):
        matrix+='<tr><th scope="row">'+k+'</th>'
        for j,l in enumerate(keys):
            if i>=j:
                matrix+='<td class="empty"></td>'
                continue
            r=labels[frozenset([k,l])]
            n=0 if r['references'] else 1 if r['summary'] else 2
            counts[n]+=1
            text=['same references','same report, different references','different report'][n]
            mark=['=','в‰ ','В·'][n]
            matrix+=f'<td class="c{n}" title="{k} / {l} вЂ” {text}">{mark}</td>'
        matrix+='</tr>'
    need(counts==[6,4,56],counts)
    page=('''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>Agent Link | Reading a conflict report</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f6f0;color:#112e33;font:17px/1.55 system-ui,sans-serif}
main{margin:auto;max-width:950px;padding:34px clamp(15px,4vw,48px) 60px}header,footer,h2{border-top:1px solid #b3c2bc}
header,footer{padding-top:14px;font-size:14px}header{font-weight:700;letter-spacing:.09em;color:#12615d}
h1,h2{line-height:1.09;letter-spacing:-.044em}h1{font-size:clamp(37px,6vw,66px);margin:34px 0 22px;max-width:800px}
h2{padding-top:24px;margin:42px 0 18px;font-size:clamp(24px,4vw,32px)}h3{margin:0 0 8px;font-size:20px}
.intro{max-width:720px;font-size:20px}p{margin:12px 0}a{color:#065e61;text-underline-offset:3px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px;margin-top:24px}
article{min-width:0;background:white;padding:22px;border-top:4px solid #176c65}article+article{border-color:#b45225}
code,.mono,.tag,table{font-family:ui-monospace,Consolas,monospace;font-size:14px}code{display:block;overflow-wrap:anywhere}
small{display:block;font-size:13px;margin:16px 0 4px;color:#48615d}details{border-bottom:1px solid #cbd4ce;padding:15px 0}
summary{cursor:pointer;font-weight:650}.tag{display:inline-block;min-width:118px;text-align:center;font-size:12px;
padding:4px 8px;margin-right:12px;border-radius:3px;letter-spacing:.02em;vertical-align:1px}
.pass,.c0{background:#cceae2;color:#07483b}.diff,.c1{background:#ffe0c9;color:#883208}
table{width:100%;table-layout:fixed;border-spacing:3px;text-align:center;line-height:1.9}td{font-weight:700}
.c2{background:#e7ece9}.empty{background:none}footer{margin-top:36px;color:#455b5b}
@media(max-width:560px){table{font-size:11px;border-spacing:1px}.tag{display:block;width:fit-content;margin:0 0 8px}summary{list-style:none}summary:after{content:" в†•"}}
@media print{body{background:#fff}details,article,table{break-inside:avoid}}
</style></head><body><main><header>RECEIPTOS VERIFY &nbsp; / &nbsp; AGENT LINK &nbsp; В· &nbsp; 28 DEC 2026 UTC</header>
<h1>One conflict report, two different decisions</h1>
<p class="intro">In both synthetic histories the provider acknowledged a stop request. In one, the caller accepted the answer. In the other, the caller disputed it.</p>
<p>Both readers returned the same <strong>review_required</strong> report. Six of seven signed payload references match. The callerвЂ™s confirmation is the only difference.</p>
<div class="grid"><article><h3>SA &nbsp; Caller accepted</h3>'''+hashes('SA')+'''</article><article><h3>SD &nbsp; Caller disputed</h3>'''+hashes('SD')+'''</article></div>
<p>Acknowledgement leaves execution and billing unknown. Neither history grants authorization.</p>
<h2>Four questions for the site verifier</h2><p>Open a row for the two input files. Each result comes from a local run of the public verifier and the website worker. All four test signatures and Crystal roots verified.</p>'''+pills+'''
<h2>Which pairs did the summary combine?</h2><p>Each cell compares two arrangements. S denotes an acknowledgement, A an acceptance and D a dispute. Repeated letters mean repeated files.</p>
<table aria-label="66 unordered comparisons">'''+matrix+'''</table>
<p><b class="pass"> = </b> 6 same sets &nbsp; <b class="diff"> в‰  </b> 4 same reports with different sets &nbsp; <b>В·</b> 56 different reports</p>
<p>The four orange cells are permutations of a single distinction. Adding a digest of the sorted reference view separates all four and preserves all six equal sets. Hashing the report by itself leaves the ambiguity intact.</p>
<p><a href="results/matrix.csv">All 198 comparisons</a> В· <a href="results/sidecar.json">Proposed reference index</a> В· <a href="README.md">Method and limits</a></p>
<footer>Local synthetic study В· Pavlo Tvardovskyi with AI assistance В· <a href="https://github.com/pipavlo82/receiptos-verify/tree/f39ac3b289be6baef1140c53976d525d8eb45c8c">Public verifier f39ac3b</a>. The four test envelopes use a demonstration key. Reproducing an outcome does not establish a real-world event.</footer></main></body></html>
''')
    for p in sorted((ROOT/'packets').glob('*/*.json'))+[ROOT/'results/matrix.csv',ROOT/'results/sidecar.json',ROOT/'README.md']:
        mime={'.json':'application/json','.csv':'text/csv','.md':'text/markdown'}[p.suffix]
        filename=(p.parent.name+'-' if 'packets' in p.parts else '')+p.name
        tag='href="'+p.relative_to(ROOT).as_posix()+'"'
        source='data:'+mime+';base64,'+base64.b64encode(p.read_bytes()).decode('ascii')
        need(page.count(tag)==1,p)
        page=page.replace(tag+' download',tag).replace(tag,'href="'+source+'" download="'+filename+'"')
    return page.encode('utf-8')

if __name__=='__main__':
    out=ROOT/'report.html'
    if '--save' in sys.argv:out.write_bytes(render())
    else:need(out.read_bytes()==render(),'report')
