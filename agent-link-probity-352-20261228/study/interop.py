"""Optional second pass. Execute only the two hash-pinned release readers on public fixtures."""
import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile
from independent.run import stage, sha, encode, require, ZIP_SHA, PREFIX
import cryptography

HERE = Path(__file__).resolve().parent
READERS = {'agent-link-mcp.mjs':'401df864e37b1d0a4467c746fd0f10fa398b4e8966cef0c96c041e7890615bfb',
           'request_check.py':'aa349fe83c2dda0da08bbd154f31d840c4d65699a185b052b3161e40b775ebb6'}

def collect(archive, executable):
    node = shutil.which(executable)
    require(node is not None,'Node.js unavailable')
    node = str(Path(node).resolve())
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        cases = stage(archive,root)
        with ZipFile(archive) as z:
            for name, digest in READERS.items():
                data = z.read(PREFIX.split('/')[0]+'/'+name)
                require(sha(data)==digest,name)
                (root/name).write_bytes(data)
        env = {k:os.environ[k] for k in ('SYSTEMROOT','WINDIR') if k in os.environ}
        env.update(TMP=temp, TEMP=temp, TMPDIR=temp, PATH=str(Path(node).parent))
        version = subprocess.check_output([node,'--version'],env=env,cwd=temp,timeout=15).decode().strip()
        commands = {'node':[node,'agent-link-mcp.mjs','check','request'],
                    'python':[sys.executable,'-IB','request_check.py']}
        results = {}
        for label,test in cases.items():
            result = results[label] = {}
            for reader,cmd in commands.items():
                p = subprocess.run(cmd+[test['code'],*test['files']], stdin=subprocess.DEVNULL,
                        cwd=temp,env=env,capture_output=True,timeout=15)
                out,err = p.stdout.decode('utf8'),p.stderr.decode('utf8')
                require(not any(x in out+err for x in [test['code'],temp,'AL49:']),'unexpected output')
                result[reader] = {'exit':p.returncode, 'stdout':out,'stderr':err}
        return {'zip':ZIP_SHA, 'readers': READERS, 'environment':{
            'os':platform.system(),'arch':platform.machine(),'python':platform.python_version(),
            'node':version,'cryptography':cryptography.__version__},'results':results}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('archive',type=Path)
    ap.add_argument('--node',default='node')
    ap.add_argument('--save',type=Path,help='save a new unscored capture instead of comparing')
    opt = ap.parse_args()
    run = collect(opt.archive,opt.node)
    print('Extended release capture SHA-256',sha(encode(run)),flush=True)
    if opt.save:
        with opt.save.open('xb') as f:
            f.write(encode(run))
    else:
        from compare import check_extended, load
        result = check_extended(run,load(HERE/'results/independent.json'))
        print(result)
