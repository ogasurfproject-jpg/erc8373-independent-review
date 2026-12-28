"""Run the independent readers on the pinned synthetic Agent Link request only."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ZIP_SHA = 'b4bf5dd32da914ccc5ed2dded42aac41ae01b868414f7762a8eadadb502604a8'
PREFIX = 'AgentLink-First-Link-MCP-1.3.0/request-cases/'
PINS = {
    "SHA256SUMS": "52740ec5cd3d5e905b7962b143a37346d00799cdf401916b6329dfd6f39e0779",
    "code.txt": "603c0a79583e965d5a633ebfd2b1a9bcfe23a5fed01dbb7feb216050b32c2d48",
    "stop.json": "342d6b5ab57d5033cf5149f56796e4fc5aeeac17661e6e5e9a1abbce70510102",
    "accept.json": "bf5f1c2d2f1b9de9513d37da553a377543727787ba9fff7c51788c44123c3f7b",
    "dispute.json": "bf1951be29cb4ef857bd90ded4a66bd3d3909a9f9035672c7ea5407750154ccf"
}
X_PIN = 'd4c6c100be7fd715ee2f2de14e8e4e9c4bef7732570e59e04d90c40a0f04180b'
FILES = dict(S="stop.json", A="accept.json", D="dispute.json", X="changed.json")
CLEAN = "S A D SS AA DD SA AS SD DS AD DA".split()
BAD = "X XX XS SX AX XA DX XD".split()
OUTCOMES = dict(S="provider_saw_stop", A="caller_accepted", D="caller_disputed")
NON_EFFECTS = dict(authorization="none", inference="unchecked", execution="unknown", billing="unknown")

def sha(b):
    return hashlib.sha256(b).hexdigest()

def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def stage(source, target):
    require(source.stat().st_size == 71127 and sha(source.read_bytes()) == ZIP_SHA, 'unexpected archive')
    with ZipFile(source) as z:
        for name, pin in PINS.items():
            b = z.read(PREFIX + name)
            require(sha(b) == pin, name)
            (target / name).write_bytes(b)
    for row in (target / "SHA256SUMS").read_text('ascii').splitlines():
        digest, file = row.split()
        require(PINS[Path(file).name] == digest, file)
    raw = (target / FILES['S']).read_bytes()
    sig = json.loads(raw)['noticed']['sig'].encode('ascii')
    changed = raw.replace(sig, (b'A' if sig[:1] != b'A' else b'B') + sig[1:])
    require(sha(changed) == X_PIN, 'changed fixture')
    (target / FILES['X']).write_bytes(changed)
    code = (target / "code.txt").read_text('ascii').strip()
    wrong = ('0' if code[0] != '0' else '1') + code[1:]
    return {('wrong-' if w else '')+seq: {'code': wrong if w else code,
            'files': [FILES[t] for t in seq]} for w, seqs in [(False, CLEAN + BAD), (True, CLEAN)] for seq in seqs}

def check(rows):
    require(set(rows) == set(CLEAN + BAD + ['wrong-'+s for s in CLEAN]) and len(rows)==32, 'matrix')
    for case, result in rows.items():
        wrong, _, letters = case.rpartition('-')
        require(result == rows[('wrong-' if wrong else '') + letters[::-1]], 'order '+case)
        if wrong or 'X' in letters:
            require(result == {'exit': 1, 'reading': None, 'reason': 'request_code' if wrong else 'signature'}, case)
            continue
        unique = set(letters)
        conflict = len(unique) > 1
        expected_count = (7 if 'S' in letters else 6) if conflict else (3 if 'S' in letters else 5)
        r = result['reading']
        refs = r['references']
        require(len(set(refs)) == len(refs) == expected_count, case)
        require(set(refs) == set().union(*(rows[c]['reading']['references'] for c in letters)), 'union '+case)
        expected = dict(**NON_EFFECTS, outcome='conflict' if conflict else OUTCOMES[letters[0]],
                        verified=not conflict, signaturesVerified=True, review=conflict,
                        distinct_records=expected_count, references=sorted(set(refs)))
        require(json.dumps(result, sort_keys=True) == json.dumps({'exit': 0, 'reading': expected},sort_keys=True),case)
    s,a,d = [set(rows[c]['reading']['references']) for c in 'SAD']
    require(len(s|a|d)==8 and len(a&d)==4 and len(s&a&d)==1, "intersection")
    require(s&a == s&d == s&a&d, "shared claim")

def run(z, node):
    import reader
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        cases = stage(z, root)
        py = {name:reader.compare(spec['code'], [root / f for f in spec['files']]) for name,spec in cases.items()}
        js = json.loads(subprocess.run([node, str(HERE/'reader.mjs')], input=json.dumps(cases).encode('ascii'),
                        cwd=root, stdout=subprocess.PIPE, check=True, timeout=60).stdout)
        for rows in [py, js]:
            check(rows)
        require(json.dumps(py, sort_keys=True)==json.dumps(js, sort_keys=True), 'reader disagreement')
        return {'archive_sha256': ZIP_SHA, 'fixtures': dict(PINS, **{'changed.json':X_PIN}),
                'python': py, 'node': js}

def encode(x):
    return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode('ascii')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('zip',type=Path)
    ap.add_argument('--node',default='node')
    ap.add_argument('--save',type=Path,help="new file only, otherwise compare with frozen results")
    ns = ap.parse_args()
    output = encode(run(ns.zip, ns.node))
    if ns.save:
        with ns.save.open('xb') as f:
            f.write(output)
    else:
        require(output==(HERE.parent/'results'/'independent.json').read_bytes(), 'different frozen result')
    print('Independent readers matched all 32 cases each. Result SHA-256',sha(output))
