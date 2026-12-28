"""Run the published CLI in a separate process for each combination."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

COMMIT = "704ac723bf70d4e024a52ef30d9a47839d412f74"
TREE = "ae272a7fd9bd3d90b1e85ea868590fccba30c244"
HERE = Path(__file__).resolve().parent
folders = {
    "R0": "umbrella/samples/r0-signed-and-enforced",
    "R1": "umbrella/samples/r1-unsigned",
    "R1B": "umbrella/samples/r1b-signed-by-another-passkey",
    "R4": "umbrella/samples/r4-backdated-statement",
    "R5": "umbrella/samples/r5-effect-after-revocation",
    "A": "runs/2026-12-15-a",
    "B": "runs/2026-12-15-b",
    "C": "runs/2026-12-17-c",
}
ALTERNATE = {k:"R5" if k=="R0" else "R0" for k in folders}
FILES = {"principal":"principal-passkey.txt","phone":"receipt-public-key.txt","gate":"gate-public-key.txt"}
MODES = ("MATCH","MISSING","DIFFERENT")
WITNESSES = ("SAMPLE","ABSENT","OTHER")
LABELS = ("fixture","principal","phone","gate","witness")
CLAIMS = ("revocation_issued","revocation_enforced","no_effect_after_revocation")


def require(v, detail):
    if not v:
        raise ValueError(detail)


def source_guard(root):
    root=root.resolve()
    require((root/".git").exists(), "Supply the pinned Git checkout")
    def git(*args):
        return subprocess.check_output(["git","--no-optional-locks","-C",str(root),*args]).strip()
    require(git("rev-parse","HEAD").decode()==COMMIT, "commit")
    require(git("rev-parse","HEAD^{tree}").decode()==TREE, "tree")
    require(not git("status","--porcelain","--untracked-files=all"), "Use an unmodified checkout")
    # Windows may have line-ending conversion enabled. Check the actual bytes too.
    import hashlib
    pins = {}
    for row in git("ls-tree","-rz","HEAD").split(b"\0"):
        if not row:
            continue
        info,name=row.split(b"\t",1)
        kind=info.split()
        require(kind[1]==b"blob" and kind[0] in (b"100644",b"100755"), "regular files only")
        path=root/name.decode("utf-8")
        data=path.read_bytes()
        blob=b"blob "+str(len(data)).encode()+b"\0"+data
        require(hashlib.sha1(blob).hexdigest()==kind[2].decode(), "changed file: "+name.decode())
        pins[name.decode()]=sha256(data).hexdigest()
    require(len(pins)==131,"inventory")
    for folder in folders.values():
        present={p.relative_to(root).as_posix() for p in (root/folder).rglob("*") if p.is_file()}
        require(present=={x for x in pins if x.startswith(folder+"/")},"fixture inventory")
    return pins


def settings():
    for case in folders:
        for p,f,g,w in product(MODES, MODES, MODES if case=="C" else ("N/A",), WITNESSES):
            yield (case,p,f,g,w)


def stage_keys(root,d):
    """Use the published public keys as controlled test values outside the run folders."""
    for case,folder in folders.items():
        for role,file in FILES.items():
            if role=="gate" and case!="C":
                continue
            b=(root/folder/file).read_bytes()
            (d/f"{case}-{role}.txt").write_bytes(b)
            if case in ("A","B","C"):
                ref=(root/"umbrella"/("altru-"+file.replace("receipt-public","phone-public"))).read_bytes()
                require(b.strip()==ref.strip(),case+role)
    for label,name in [("SAMPLE","samples/witness-public-key.txt"),("OTHER","altru-witness-public-key.txt")]:
        (d/(label+".txt")).write_bytes((root/"umbrella"/name).read_bytes())
    def value(path):
        return base64.urlsafe_b64decode(path.read_bytes().strip()+b"===")
    sample=value(d/"SAMPLE.txt")
    require(sample!=value(d/"OTHER.txt"),"different witness keys")
    for case,folder in folders.items():
        if case.startswith("R"):
            require(value(root/folder/"witness-public-key.txt")==sample,case)
        for role in ("principal","phone"):
            require(value(d/f"{case}-{role}.txt")!=value(d/f"{ALTERNATE[case]}-{role}.txt"),case+role)
    require(value(d/"C-gate.txt")!=sample,"different gate")
    return {p.stem:sha256(value(p)).hexdigest() for p in sorted(d.glob("*.txt"))}


def options(d,key):
    case,p,f,g,w=key
    files={}
    for role,choice in zip(FILES,(p,f,g)):
        if choice=="MATCH":
            files[role]=d/f"{case}-{role}.txt"
        elif choice=="DIFFERENT":
            files[role]=d/("SAMPLE.txt" if role=="gate" else f"{ALTERNATE[case]}-{role}.txt")
    if w!="ABSENT":
        files["witness"]=d/(w+".txt")
    return files


def invoke(root,folder,files):
    cmd=[sys.executable,"-I","-B","-X","utf8",str(root/"umbrella/read_umbrella.py"),str(folder)]
    for role,path in files.items():
        cmd.extend(["--"+role+"-key",str(path)])
    process=subprocess.run(cmd,cwd=root/"umbrella",capture_output=True,timeout=75)
    require(process.returncode in (0,2) and not process.stderr, process.stderr[:150])
    data=json.loads(process.stdout)
    require(("refused" in data)==(process.returncode==2),"CLI contract")
    if process.returncode==2:
        require(set(data)=={"refused"},"unexpected verdict in refusal")
    return {"exit":process.returncode,"body":data}


def collect(root,d):
    def one(key):
        return key,invoke(root,root/folders[key[0]],options(d,key))
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(one, settings()))


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    require(len(sys.argv)==3,"expected checkout and new raw capture path")
    before=source_guard(root)
    with tempfile.TemporaryDirectory() as tmp:
        keys=Path(tmp)
        stage_keys(root,keys)
        records=collect(root,keys)
    require(before==source_guard(root),"source changed")
    print("CLI runs",len(records),"refused",sum(v["exit"]==2 for v in records.values()))
    with Path(sys.argv[2]).open("xb") as out:
        out.write((json.dumps(list(records.items()),sort_keys=True,separators=(",",":"))+"\n").encode())
