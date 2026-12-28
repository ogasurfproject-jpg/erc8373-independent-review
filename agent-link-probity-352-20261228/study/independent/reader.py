"""Independent Python reader. Limited to the three public desktop sample shapes."""
import base64
import hashlib
import json
import re
import stat
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

AUDIENCE = 'https://agent-link-open.agentlink-lab.workers.dev'
DOMAIN = b'AgentLink/Federation/3.7\n'
FORMAT = 'AgentLink/Stop/1'
COMMON = set('at aud key kind nonce'.split())
TIME = 1798386604

class InvalidRecord(ValueError):
    pass

def ensure(condition, why='shape'):
    if not condition:
        raise InvalidRecord(why)

def unique(items):
    d = dict(items)
    ensure(len(d)==len(items))
    return d

def compact(x, sort=True):
    return json.dumps(x, separators=(',',':'), ensure_ascii=False, sort_keys=sort).encode('utf8')

def digest(b):
    return hashlib.sha256(b).hexdigest()

def decode(s, size):
    ensure(type(s) is str and re.fullmatch('[A-Za-z0-9_-]+',s))
    b = base64.urlsafe_b64decode(s+'='*(-len(s)%4))
    ensure(len(b)==size and base64.urlsafe_b64encode(b).decode().rstrip('=')==s)
    return b

def hexref(x):
    ensure(type(x) is str and re.fullmatch('[a-f0-9]{64}',x))
    return x

def read(path, code):
    info = path.lstat()
    ensure(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=16384)
    b = path.read_bytes()
    obj = json.loads(b.decode('utf8'), object_pairs_hook=unique)
    ensure(type(obj) is dict and compact(obj,False)+b'\n' == b)
    references = set()

    def statement(name, kind, extra, signer=None):
        env = obj[name]
        ensure(type(env) is dict and set(env)=={'p','sig'})
        p = env['p']
        ensure(type(p) is dict and set(p)==COMMON|set(extra.split()))
        ensure(p['kind']==kind and p['aud']==AUDIENCE and re.fullmatch('[0-9a-f]{32}',p['nonce']))
        ensure(type(p['at']) is int and p['at']==TIME)
        ensure(signer is None or p['key']==signer)
        pk = Ed25519PublicKey.from_public_bytes(decode(p['key'],32))
        msg = DOMAIN+compact(p)
        pk.verify(decode(env['sig'],64),msg)
        ref = digest(msg)
        references.add(ref)
        return p,ref

    if 'intent' in obj:
        ensure(set(obj)=={'format','intent','claim','noticed'} and obj['format']==FORMAT)
        i,stop = statement('intent','stop48','job service')
        c,claim = statement('claim','claim48','job')
        caller,provider = i['key'],c['key']
        n,_ = statement('noticed','noticed48','job stop claim',provider)
        service,job = hexref(i['service']),hexref(i['job'])
        ensure(c['job']==n['job']==job and n['stop']==stop and n['claim']==claim)
        ensure(max(c['at'],i['at'])<=n['at'])
        outcome = 'provider_saw_stop'
    else:
        ensure(set(obj)=={'offer','call','claim','answer','confirm'})
        o,service = statement('offer','publish48','label limit listed peer until')
        provider,caller = o['key'],o['peer']
        ensure(o['label']=='sealed49-bytes' and all(type(o[k]) is int for k in ['limit','listed','until']))
        ensure(o['limit']==1 and o['listed']==0 and o['until']==TIME+240)
        call,job = statement('call','call48','service text',caller)
        c,claim = statement('claim','claim48','job',provider)
        a,answer = statement('answer','answer48','job claim text',provider)
        f,_ = statement('confirm','confirm48','job answer decision',caller)
        ensure(call['service']==service and c['job']==a['job']==f['job']==job)
        ensure(a['claim']==claim and f['answer']==answer)
        ensure(o['at']<=call['at']<=c['at']<=a['at']<=f['at']<o['until'])
        for p,length in [(call,64),(a,56)]:
            ensure(p['text'].startswith('AL49:'))
            decode(p['text'][5:],length)
        ensure(f['decision'] in ['accept','dispute'])
        outcome = 'caller_accepted' if f['decision']=='accept' else 'caller_disputed'
    ensure(caller!=provider)
    ensure(digest(compact([FORMAT,caller,provider,service,job]))==code, 'request_code')
    return outcome,references

def compare(code, paths):
    try:
        ensure(1<=len(paths)<=2)
        hexref(code)
        facts = [read(p,code) for p in paths]
        labels = {label for label,_ in facts}
        refs = sorted(set().union(*(refs for _,refs in facts)))
        review = len(labels)>1
        return {'exit':0, 'reading':dict(outcome='conflict' if review else labels.pop(),
                verified=not review, review=review, signaturesVerified=True,
                references=refs, distinct_records=len(refs),
                authorization='none', inference='unchecked', execution='unknown', billing='unknown')}
    except InvalidSignature:
        reason = 'signature'
    except InvalidRecord as err:
        reason = str(err)
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        reason = 'shape'
    return {'exit':1,'reading':None,'reason':reason}
