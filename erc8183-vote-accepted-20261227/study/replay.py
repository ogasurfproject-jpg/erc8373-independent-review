"""Reproduce the event experiment in a fresh temporary directory."""
import argparse, gzip, io, json, os, sys, subprocess, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from build import sha, check, extract, compile_both, controls
from audit import audit, packed, pretty
import test_reader

def integrity():
    entries={}
    for line in (ROOT/'SHA256SUMS').read_text(encoding='ascii').splitlines():
        pin,file=line.split('  ',1)
        path=ROOT/file
        check(path.resolve().is_relative_to(ROOT) and file not in entries,file)
        check(sha(path.read_bytes())==pin,'modified file '+file)
        entries[file]=pin
    required={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*')
              if p.is_file() and '__pycache__' not in p.parts and p!=ROOT/'SHA256SUMS'}
    check(set(entries)==required,'manifest coverage differs')
    print('Package hashes match for',len(entries),'files.')

def rvr(base,data,comparison):
    old=data['legacy/window/allow']['records']
    new=data['instrumented/window/allow']['records']
    logs={'old'+k:old[k]['logs'] for k in ('H18','T1')}
    logs.update({k:new[k]['logs'] for k in ('H17','H18','T1','X1','X2','X3')})
    env={k:v for k,v in os.environ.items() if k.upper() in {
        'SYSTEMROOT','WINDIR','PATH','PATHEXT','HOME','USERPROFILE','APPDATA',
        'TEMP','TMP','TMPDIR','LOCALAPPDATA','COMSPEC','PROGRAMFILES'}}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    proc=subprocess.run(['node',str(ROOT/'receiptos.mjs'),str(base)],cwd=base,
                        input=packed(comparison|dict(logs=logs)),capture_output=True,env=env,timeout=80)
    check(proc.returncode==0,proc.stderr.decode(errors='replace')[-1200:])
    return pretty(json.loads(proc.stdout))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspect',action='store_true',help='Use saved streams and Python standard library only')
    parser.add_argument('--solc',help='Path to installed Solidity 0.8.24 compiler')
    args=parser.parse_args()
    check(__debug__,'Use standard Python without -O')
    integrity()
    suite=unittest.defaultTestLoader.loadTestsFromModule(test_reader)
    report=unittest.TextTestRunner().run(suite)
    check(report.wasSuccessful() and report.testsRun==16,'reader tests')
    raw=gzip.decompress((ROOT/'results/logs.json.gz').read_bytes())
    with tempfile.TemporaryDirectory(prefix='ev8183-') as tmp:
        work=Path(tmp)
        base=extract(work)
        if args.inspect:
            data=json.loads(raw)
        else:
            import capture
            compile_both(work,base,args.solc)
            controls(work/'instrumented',args.solc)
            data=capture.capture(work,base)
        check(packed(data)==raw,'recording differs '+sha(packed(data)))
        files,pair=audit(base,data)
        import render
        check(render.render(files)==(ROOT/'comparison.html').read_bytes(),'comparison page mismatch')
        if not args.inspect:
            files['receiptos.json']=rvr(base,data,pair)
        for name,b in files.items():
            check((ROOT/'results'/name).read_bytes()==b,'output mismatch '+name)
        print('328 event streams, 316 frozen comparisons and 12 controls matched.')
        if args.inspect:
            print('Inspection only. No EVM or native adapter execution.')
        else:
            print('Fresh local EVM data matched. Seven native RVR checks reproduced, including two expected mismatches.')
    print('PASS')

if __name__=='__main__':
    main()
