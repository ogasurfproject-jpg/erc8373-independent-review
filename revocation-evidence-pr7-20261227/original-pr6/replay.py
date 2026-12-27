"""Read-only comparison for altrudev/revocation-evidence#6, kept separate from its reader."""
import argparse
import base64
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PIN_DIGEST = 'a07e55888614b584d0cff6d9bc27844ab6a7356760649a51123b9d8f37b0be72'
NAMES = ('revocation_issued', 'revocation_enforced', 'no_effect_after_revocation')
YES, HOLD, NO = 'ESTABLISHED', 'NOT_ESTABLISHED', 'CONTRADICTED'
STATES = ('MATCH', 'MISSING', 'DIFFERENT')
if not __debug__:
    raise SystemExit('Run without -O so all assertions are active.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + '\n').encode()


def fp(text):
    s = text.strip()
    return digest(base64.urlsafe_b64decode(s + b'=' * (-len(s) % 4)))


def verify_checkout(root, pins):
    def git(*args):
        return subprocess.check_output(['git', '--no-optional-locks', '-C', str(root), *args])
    assert git('rev-parse', 'HEAD').decode().strip() == pins['head']
    assert not git('status', '--porcelain', '--untracked-files=no')
    for rel, expected in pins['upstream_sources'].items():
        assert digest((root / rel).read_bytes()) == expected, rel
    for scope in pins['scopes'].values():
        d = root / scope['dir']
        actual = {p.relative_to(d).as_posix(): digest(p.read_bytes())
                  for p in d.rglob('*') if p.is_file()}
        assert actual == scope['files'], scope['dir']
        assert git('rev-parse', pins['base'] + ':' + scope['dir']) == git(
            'rev-parse', pins['head'] + ':' + scope['dir'])


def run_native(root, scope, key):
    command = [sys.executable, '-I', '-B', '-X', 'utf8', str(root/'umbrella/read_umbrella.py'),
               str(root/scope['dir'])]
    if key is not None:
        command += ['--witness-key', str(key)]
    proc = subprocess.run(command, capture_output=True, timeout=60)
    assert proc.returncode in (0, 2) and not proc.stderr, proc.stderr[:300]
    result = json.loads(proc.stdout)
    if proc.returncode:
        assert 'refused' in result and 'result' not in result
        return {'exit': proc.returncode, 'refused': result['refused']}
    return {'exit': 0, 'claims': [result['result'][n]['status'] for n in NAMES],
            'findings': [result['result'][n]['findings'] for n in NAMES],
            'anchor_seen': result['derived_input']['revocation']['time_witnessed'],
            'trusted_head_used': result['derived_input']['sink']['head']['signed']}


def witness_trials(root, pins, independent):
    """Only the witness key is configurable on the actual PR command line."""
    sample = root/'umbrella/samples/witness-public-key.txt'
    outside = root/'umbrella/altru-witness-public-key.txt'
    assert fp(sample.read_bytes()) == pins['scopes']['R0']['role_sha256']['witness']
    assert fp(outside.read_bytes()) == pins['witness_control_sha256'] != fp(sample.read_bytes())
    trials = {}
    for key, scope in pins['scopes'].items():
        rows = {}
        for flag, source in [('SAMPLE', sample), ('OMITTED', None), ('ALTRU', outside)]:
            rows[flag] = run_native(root, scope, source)
        if key != 'C':
            assert rows['SAMPLE']['claims'] == independent[key]['raw_comparison']
            assert rows['SAMPLE']['trusted_head_used'] is True
            assert rows['OMITTED']['claims'] == [YES, YES, HOLD if key=='R0' else NO]
            assert rows['OMITTED']['trusted_head_used'] is False
            assert rows['ALTRU']['exit']==2 and 'signature' in rows['ALTRU']['refused']
        else:
            assert all(v['claims']==independent[key]['raw_comparison'] and not v['trusted_head_used']
                       for v in rows.values())
        trials[key] = rows
    return trials


def configured_keys(sources, id_, requested, alternate_witness):
    current = sources[id_]['role_sha256']
    different = sources['R0' if id_ != 'R0' else 'R5']['role_sha256']
    alt = dict(different, gate=sources['R0']['role_sha256']['witness'], witness=alternate_witness)
    return {r: current[r] if value == 'MATCH' else alt[r]
            for r, value in requested.items() if value != 'MISSING'}


def evaluate(raw, configuration):
    """VK-1 consumer decisions for intact records. Native CLI refusals stay separate."""
    state = {r: ('MISSING' if r not in configuration else
                 'MATCH' if configuration[r] == value else 'DIFFERENT')
             for r, value in raw['role_sha256'].items()}
    gated = 'gate' in state
    dependencies = {'statement': ['principal', 'phone'], 'time': ['witness'],
                    'attempts': ['phone'] + (['gate'] if gated else []),
                    'effects': ['phone', 'witness']}
    def reasons(roles):
        out = []
        for role in roles:
            if role == 'witness' and not raw['anchor_covered']:
                out.append('NO_SIGNED_HEAD')
            elif state[role] != 'MATCH':
                out.append(role.upper() + '_' + state[role])
        return out
    report = {k: reasons(deps) for k, deps in dependencies.items()}
    blockers = [report['statement'] + report['time'], report['attempts'], report['effects']]
    status = [verdict if not reason else HOLD
              for verdict, reason in zip(raw['raw_comparison'], blockers)]
    return {'bindings':state, 'unresolved':report, 'reliance':status,
            'later_effect_observed':bool(raw['after_effect_rows']),
            'open_session_observed':'open' in raw['recorded_refusals']}


def compare(pins, observations):
    scopes = pins['scopes']
    table = {}
    for id_, raw in observations.items():
        roles = ['principal', 'phone', 'gate' if id_ == 'C' else 'witness']
        rows = []
        for values in itertools.product(STATES, repeat=3):
            requested = dict(zip(roles, values))
            config = configured_keys(scopes, id_, requested, pins['witness_control_sha256'])
            row = evaluate(raw, config)
            assert row['bindings'] == requested
            # Direct expectations for these fixed cases, separate from the dependency map.
            principal, phone, other = [x == 'MATCH' for x in values]
            if id_ == 'C':
                assert row['reliance'] == [HOLD, HOLD, HOLD]
                assert bool(row['unresolved']['attempts']) == (not (phone and other))
                assert not row['open_session_observed']
            else:
                assert row['reliance'][0] == (YES if principal and phone and other else HOLD)
                assert row['reliance'][1] == (YES if phone else HOLD)
                assert row['reliance'][2] == ((NO if id_ == 'R5' else YES) if phone and other else HOLD)
                assert row['later_effect_observed'] == (id_=='R5')
            assert bool(row['unresolved']['statement']) == (not (principal and phone))
            rows.append(row)
        assert len(rows)==27
        table[id_] = rows
    return table


def make_results(root):
    policy = (HERE/'POLICY.md').read_bytes()
    source = (HERE/'pins.json').read_bytes()
    assert digest(source) == PIN_DIGEST
    pins = json.loads(source)
    verify_checkout(root,pins)
    observations = json.loads(subprocess.check_output(
        ['node',str(HERE/'read-fixed.mjs'),str(root)], timeout=60))
    assert set(observations) == set(pins['scopes'])
    assert sum(value for row in observations.values() for k,value in row.items()
               if k.endswith('_signatures')) == 39
    native = witness_trials(root,pins,observations)
    rows = compare(pins,observations)
    verify_checkout(root,pins)
    return {'pin_table_sha256':PIN_DIGEST, 'policy_sha256':digest(policy),
            'claim_order':list(NAMES), 'independent':observations,
            'pr6_cli':native,'vk1_consumer':rows}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--save', type=Path, help='Write a new result to a previously unused path')
    args = parser.parse_args()
    result = encode(make_results(args.checkout.resolve()))
    if args.save:
        with args.save.open('xb') as dest:
            dest.write(result)
    else:
        assert result == (HERE/'results.json').read_bytes(), 'Results differ from the frozen output'
    print('3 fixtures, 39 verified signatures, 9 native CLI invocations, 81 VK-1 policy rows')
    print('Result SHA-256', digest(result))
