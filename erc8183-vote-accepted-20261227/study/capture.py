"""Generate authentic local EVM event streams. No network peer or user wallet is used."""
from pathlib import Path
from collections import defaultdict
from contextlib import contextmanager
from itertools import groupby
from functools import lru_cache
import http.client, json, os, socket, subprocess, time
from eth_abi import encode
from Crypto.Hash import keccak
from build import check, executable
import reader

T=1800000000
def keccak256(b):
    return keccak.new(data=b,digest_bits=256).digest()
def hx(b):
    return '0x'+b.hex()
def blob(types,values):
    return encode(types.split(',') if types else [],values)
def call(sig,*args):
    return hx(keccak256(sig.encode())[:4]+blob(sig.split('(')[1][:-1],args))
def qty(v):
    return int(v,16)
def verify_topics():
    sigs={'VersionOpened(bytes32,bytes32,bytes32)':reader.OPEN,
          'ActorAppointed(bytes32,address)':reader.APPOINT,'VoteAccepted(bytes32,address,bool)':reader.VOTE,
          'Conflict(bytes32,address)':reader.CONFLICT,'Consent(bytes32,address,uint8)':reader.CONSENT}
    check(all(hx(keccak256(s.encode()))==h for s,h in sigs.items()),'event topic pin')

class Node:
    def __init__(self,port):
        self.http=http.client.HTTPConnection('127.0.0.1',port,timeout=12)
        self.number=0
    def rpc(self,method,*params):
        self.number+=1
        raw=json.dumps(dict(id=self.number,jsonrpc='2.0',method=method,params=params))
        self.http.request('POST','/',raw,{'Content-Type':'application/json'})
        response=self.http.getresponse()
        ans=json.loads(response.read())
        if 'error' in ans:
            raise RuntimeError((method,ans['error'].get('message','RPC failure')))
        check(ans['id']==self.number,method)
        return ans['result']
    def block(self,timestamp,operations):
        hashes=[]
        for who,to,data in operations:
            tx=dict(gas='0x4c4b40',gasPrice='0x77359400',data=data)
            tx['from']=who
            if to: tx['to']=to
            hashes.append(self.rpc('eth_sendTransaction',tx))
        self.rpc('evm_setNextBlockTimestamp',timestamp)
        self.rpc('evm_mine')
        block=self.rpc('eth_getBlockByNumber','latest',False)
        check(block['transactions']==hashes and qty(block['timestamp'])==timestamp,'transaction order or tick drift')
        receipts=[self.rpc('eth_getTransactionReceipt',h) for h in hashes]
        for ix,r in enumerate(receipts):
            check(r['blockHash']==block['hash'] and r['transactionHash']==hashes[ix] and
                  qty(r['transactionIndex'])==ix,'receipt position')
        return block,receipts

@contextmanager
def local_chain():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    args=[executable('anvil'),'--quiet','--no-mining','--no-cors','--host','127.0.0.1',
          '--port',str(port),'--timestamp',str(T-1000),'--chain-id','31337',
          '--hardfork','shanghai','--order','fifo','--threads','2']
    proc=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    node=Node(port)
    try:
        for _ in range(125):
            check(proc.poll() is None,'local Anvil stopped at startup')
            try:
                value=node.rpc('eth_chainId')
                break
            except OSError:
                node.http.close()
                time.sleep(.04)
        else:
            raise RuntimeError('Local Anvil did not start')
        check(qty(value)==31337 and node.rpc('web3_clientVersion').lower().startswith('anvil'),'local chain')
        yield node
    finally:
        node.http.close()
        if proc.poll() is None:
            proc.terminate()
            try: proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=6)

def deploy(node,build,mode,rule,instrumented):
    deployer,client,provider,observer,a,b,caller=node.rpc('eth_accounts')[:7]
    def send(t,who,to,data):
        block,rs=node.block(T+t,[(who,to,data)])
        check(qty(rs[0]['status'])==1,'setup at tick '+str(t))
        return rs[0]
    def create(t,artifact,types,values):
        raw=json.loads((build/'out'/(artifact+'.json')).read_bytes())['bytecode']['object']
        return send(t,deployer,None,raw+blob(types,values).hex())['contractAddress']
    token=create(-2,'Harness.t.sol/TestUnits','address',[client])
    core=create(-1,'ACPCore.sol/ACPCore','address',[token])
    raw0=b'tp8183-b01t-deliverable-v0.4'
    d0,d1,dx=(keccak256(raw0[:-1]+bytes([n])) for n in (52,53,54))
    criteria=keccak256(b'tp8183-b01t-criteria-v0.4')
    cutoff=(mode=='window')
    may_return=(rule=='allow')
    decision=create(0,'Review.sol/Review','address,address,address,address,address,address,bytes32,bytes32,bool,bool',
                    [core,client,provider,observer,a,b,criteria,d0,cutoff,may_return])
    zero='0x'+'00'*20
    send(1,client,core,call('createJob(address,address,uint256,string,address)',provider,decision,T+100,'Fixed evaluator and criteria',zero))
    send(2,client,decision,call('bind(uint256)',1))
    send(3,client,core,call('setBudget(uint256,uint256,bytes)',1,100,b''))
    send(4,client,token,call('approve(address,uint256)',core,100))
    send(5,client,core,call('fund(uint256,uint256,bytes)',1,100,b''))
    send(6,provider,core,call('submit(uint256,bytes,bytes)',1,raw0,b''))
    terms=keccak256(blob('string,bytes32,bool,bool,address,address,address,address,address,uint256',
        ['revision-policy/1',criteria,cutoff,may_return,client,provider,observer,a,b,T]))
    parent=keccak256(blob('uint256,address,address,uint256,bytes32,uint256,bytes32',[31337,core,decision,1,terms,0,d0]))
    revision=keccak256(blob('string,bytes32,uint256,bytes32',['version',parent,1,d1]))
    first=send(79,observer,decision,call('activate(bytes32)',parent))['blockNumber']
    anchor=dict(evaluator=decision,parent=hx(parent),revision=hx(revision),content=hx(d1),original=a,
                eligible=([a,b] if may_return else [b]),instrumented=instrumented)
    actions={'S':(caller,decision,call('settle()')),'F':(caller,core,call('claimRefund(uint256)',1))}
    for op,who,digest in [('PP',provider,d1),('PC',client,d1),('PX',client,dx),('P0',provider,d0),('C0',client,d0)]:
        actions[op]=(who,decision,call('approveVersion(bytes32,bytes32)',parent,digest))
    for op,who,target in [('PA',provider,a),('CA',client,a),('PB',provider,b),('CB',client,b),('XA',a,a),('CX',client,a)]:
        actions[op]=(who,decision,call('approveActor(bytes32,address)',parent if op=='CX' else revision,target))
    for suffix,who,subject in [('0',a,parent),('1',a,revision),('B',b,revision)]:
        for letter in 'YN':
            actions[letter+suffix]=(who,decision,call('vote(bytes32,bool)',subject,letter=='Y'))
    bytecode=node.rpc('eth_getCode',decision,'latest')
    codehash=hx(keccak256(bytes.fromhex(bytecode[2:])))
    return dict(anchor=anchor,codehash=codehash,actions=actions,token=token,core=core,first=first,
                client=client,provider=provider,A=a,B=b)

TERMINAL={hx(keccak256(s.encode())):c for s,c in [('JobCompleted(uint256,bytes)','C'),
                                               ('JobRejected(uint256,bytes)','R'),('JobExpired(uint256)','F')]}
FIELDS=('address','blockNumber','transactionIndex','logIndex','topics','data','removed')

def project(row):
    return {k:row[k] for k in FIELDS}

def collect(node,s,stimuli):
    anchor=s['anchor']
    stream=[]
    blocks=[]
    end=''
    gas_receipts=0
    for tick,group in groupby(stimuli,key=lambda step:step[0]):
        operations=[op for _,op in group if op!='E']
        b,receipts=node.block(T+tick,[s['actions'][op] for op in operations])
        blocks.append([tick,qty(b['number']),len(operations)])
        for op,r in zip(operations,receipts):
            success=(qty(r['status'])==1)
            check(success==(op!='F' or not end),'unexpected transaction status '+op)
            gas_receipts+=1
            for row in r['logs']:
                check(row['blockHash']==b['hash'] and row['transactionHash']==r['transactionHash'],'wrong log')
                if row['address']==anchor['evaluator']:
                    stream.append(row)
                if row['address']==s['core'] and row['topics'][0] in TERMINAL:
                    check(not end and qty(row['topics'][1])==1,'terminal uniqueness')
                    end=TERMINAL[row['topics'][0]]+str(tick)
    observed=node.rpc('eth_getLogs',dict(address=anchor['evaluator'],fromBlock=s['first'],toBlock='latest'))
    check(observed==stream,'RPC log query and receipts diverged')
    balance=[qty(node.rpc('eth_call',dict(to=s['token'],data=call('balanceOf(address)',s[k])),'latest'))
             for k in ('client','provider','core')]
    check(end and balance==([0,100,0] if end.startswith('C') else [100,0,0]),'terminal balances')
    return dict(blocks=blocks,logs=[project(row) for row in observed],outcome=end,balances=balance,
                receipts=gas_receipts)

def schedules(base):
    sys_path=str(base)
    import sys
    sys.path.insert(0,sys_path)
    import orders,model
    cases=[(k,rule,string) for k,rule,string,*rest in model.definitions()]
    cases.extend((k,'allow',s) for k,s in orders.schedules())
    cases.extend([('X1','allow','85 Y0,89 N0,90 PP PC PA Y0 CA,97 S'),
                  ('X2','allow','85 Y0,89 N0,90 PP PC PA CA Y1 Y1,97 S'),
                  ('X3','allow','85 Y0,89 N0,90 PP PC PA S CA,97 S')])
    return [(k,r,model.expand(string)+[(100,'E'),(101,'F')]) for k,r,string in cases]

def capture(work,base,focus=None):
    verify_topics()
    groups={}
    ordered=schedules(base)
    for instrumented in (False,True):
        version='instrumented' if instrumented else 'legacy'
        for mode in ('window','untilSettlement'):
            for rule in (('allow','replace') if instrumented else ('allow',)):
                cases=[(k,t) for k,r,t in ordered if r==rule and
                       (instrumented or k in ('H17','H18','T1')) and (focus is None or k in focus)]
                if not cases:continue
                key='/'.join([version,mode,rule])
                with local_chain() as node:
                    s=deploy(node,work/version,mode,rule,instrumented)
                    related={}
                    groups[key]=dict(anchor=s['anchor'],runtimeKeccak256=s['codehash'],records=related)
                    for case,events in cases:
                        checkpoint=node.rpc('evm_snapshot')
                        try:
                            related[case]=collect(node,s,events)
                        except Exception as e:
                            raise RuntimeError(key+'/'+case) from e
                        check(node.rpc('evm_revert',checkpoint),'restore failed')
                print(key,len(related),'traces',sum(v['receipts'] for v in related.values()),'scenario receipts',flush=True)
    return groups
