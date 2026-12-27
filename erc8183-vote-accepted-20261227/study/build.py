"""Build the legacy and instrumented versions in disposable, separate folders."""
import json, os, sys, shutil, subprocess, zipfile, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN='cce3037823989a40b4e104c622e9f3bcd09efae67ab416ed2034bfa281bf5782'
OLD='8f39388d6946ddf7ab0869eb5725a34e07e5a3b13d6917f1f52eea0b70a0240f'
NEW='1a1cbaa5be30c83e2b7618599edc3671024ea2f561e638070299e41cd07bf9d4'
def sha(b):
    return hashlib.sha256(b).hexdigest()

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def extract(work):
    filename=ROOT/'base'/'ERC8183-Revision-Authority-20261227.zip'
    check(sha(filename.read_bytes())==PIN,'base zip')
    base=work/'original'
    with zipfile.ZipFile(filename) as z:
        check(len(z.namelist())==62,'entry count')
        for name in z.namelist():
            dst=base/Path(name).relative_to(filename.stem)
            check(dst.resolve().is_relative_to(base.resolve()),name)
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(z.read(name))
    check(sha((base/'src/Review.sol').read_bytes())==OLD,'old source')
    revised=(ROOT/'src/Review.sol').read_bytes()
    check(sha(revised)==NEW,'revised source')
    drop=b''.join(line for line in revised.splitlines(True) if b'VoteAccepted' not in line)
    check(sha(drop)==OLD,'only declaration and emission can change')
    return base

def executable(name):
    loc=shutil.which(name) or str(Path.home()/'.foundry/bin'/(name+('.exe' if os.name=='nt' else '')))
    check(Path(loc).is_file(),name+' unavailable')
    return loc

def compile_both(work,base,solc=None):
    sys.path.insert(0,str(base))
    import replay as prev
    prev.integrity(base)
    solc=prev.get_solc(solc)
    for name in ['legacy','instrumented']:
        folder=work/name
        for d in ['src','test','vendor/erc8183-reference','vendor/openzeppelin-contracts']:
            shutil.copytree(base/d,folder/d)
        shutil.copyfile(base/'foundry.toml',folder/'foundry.toml')
        (folder/'raw').mkdir()
        if name=='legacy':
            p=subprocess.run([executable('forge'),'build','--offline','--use',str(solc),'-j','3'],
                cwd=folder,capture_output=True,env=prev.safe_env(),timeout=180)
            check(p.returncode==0,(p.stdout+p.stderr).decode(errors='replace')[-800:])
        else:
            shutil.copyfile(ROOT/'src/Review.sol',folder/'src/Review.sol')
            prev.generate.generate(folder)
            prev.orders.render(folder)
            prev.run_forge(folder,solc,319,new=True)
            main,extra=prev.model.matrix(),prev.orders.matrix()
            all_traces=prev.observed(folder/'raw')
            check(set(all_traces)==set(main)|set(extra),'scenario coverage')
            a,b={k:all_traces[k] for k in main},{k:all_traces[k] for k in extra}
            check(prev.comparison(main,a)+prev.comparison(extra,b,True)==3136,'step count')
            for f,data in prev.evidence(a,b).items():
                prev.match_file(f,data)
            print('All 3,136 scheduled steps matched the frozen run. Five derived files match byte for byte.')
        for a in ('Review.sol/Review','Harness.t.sol/TestUnits','ACPCore.sol/ACPCore'):
            check((folder/'out'/(a+'.json')).is_file(),a+' artifact missing')
    return True

def controls(folder,solc=None):
    import replay as prev
    solc=prev.get_solc(solc)
    shutil.copyfile(ROOT/'EventControls.t.sol',folder/'test/EventControls.t.sol')
    proc=subprocess.run([executable('forge'),'test','--offline','--use',str(solc),'-j','3',
                        '--match-contract','^EventControls$'],cwd=folder,
                        capture_output=True,env=prev.safe_env(),timeout=180)
    text=(proc.stdout+proc.stderr).decode(errors='replace')
    check(proc.returncode==0 and text.count('[PASS]')==8, text[-1400:])
    print('Eight direct return and log-count controls passed for H18, X1, X2 and X3.')
