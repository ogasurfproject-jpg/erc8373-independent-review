"""Offline receipt review. With --verifier, rerun the public engines as well."""
from pathlib import Path
import hashlib, subprocess,sys, argparse, shutil, os
root=Path(__file__).resolve().parent
pin='f39ac3b289be6baef1140c53976d525d8eb45c8c'
tree='2ec67e1c046f079234c0c7fd2d1db15a567dcf04'
def require(ok,label):
    if not ok:raise SystemExit('Check failed for '+str(label))
def check_files():
    files={}
    for line in (root/'SHA256SUMS').read_text('utf8').splitlines():
        h,name=line.split('  ',1)
        file=root/name
        require(name not in files and file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(root),name)
        require(hashlib.sha256(file.read_bytes()).hexdigest()==h,name)
        files[name]=h
    names={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
    require(names==set(files)|{'SHA256SUMS'},'unexpected or missing file')
    print(len(files),'file digests matched the local manifest.',flush=True)

def execute(*args):
    subprocess.run(args,cwd=root,check=True,timeout=180,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})

def run(vf):
    check_files()
    python=[sys.executable,'-IB','-X','utf8']
    execute(*python,root/'code/audit.py')
    execute(*python,root/'code/sidecar.py')
    execute(*python,root/'code/report.py')
    if vf is None:
        print('Offline check complete. Only the PRF evaluator and Python analyses ran again.')
        print('Use --verifier for fresh TSEI, RVR, Semantic ABI, Crystal and signature checks.')
        return
    vf=vf.resolve()
    if (vf/'.git').exists() and shutil.which('git'):
        def git(*args):
            return subprocess.check_output(['git','-C',str(vf),*args],text=True).strip()
        require(git('rev-parse','HEAD')==pin and git('rev-parse','HEAD^{tree}')==tree,'public verifier revision')
        require(not git('status','--porcelain','--untracked-files=no'),'tracked verifier changes')
    node,bun=shutil.which('node'),shutil.which('bun')
    require(node and bun and shutil.which('python'),'node, bun and python on PATH')
    execute(bun,root/'code/tsei.mjs')
    execute(*python,root/'code/rvr.py',vf)
    execute(node,root/'code/abi.mjs',vf)
    execute(node,root/'code/website.mjs',vf)
    check_files()
    print('All public engines matched. No hosted verification request was made.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verifier',type=Path,help='path to the pinned receiptos-verify checkout with dependencies installed')
    run(p.parse_args().verifier)
