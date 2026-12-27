"""A small partial order oracle and an exhaustive same-tick schedule generator."""
import itertools
from pathlib import Path
import generate
import model

def schedules():
    for index, mix in enumerate(itertools.permutations(('PP','PC','PA','CA','Y1')), 1):
        yield ('P%03d' % index, '85 Y0,89 N0,90 '+' '.join(mix)+',97 S')
    yield 'T1','85 Y0,89 N0,90 PP PC PA Y1 CA Y1,97 S'
    yield 'T2','85 Y0,89 N0,90 PP PC PA Y1 CA,91 Y1,97 S'

def classify(schedule):
    # For this family only. No evaluator-state simulation.
    sequence=[a for t,a in model.expand(schedule) if t==90]
    admitted=max(sequence.index('PC'),sequence.index('PP'))
    earliest=min(sequence.index('CA'),sequence.index('PA'))
    appointed=max(sequence.index('CA'),sequence.index('PA'))
    if earliest < admitted:
        return ('D','F101')
    return ('A','C97' if 'Y1' in sequence[appointed+1:] else 'F101')

def matrix():
    return {key+'/'+policy:model.evaluate('allow',events,policy=='window')
            for key,events in schedules() for policy in ('window','untilSettlement')}

def render(where):
    source=['// SPDX-License-Identifier: MIT','pragma solidity ^0.8.24;',
            'import {Harness} from "./Harness.t.sol";']
    for index,(key,events) in enumerate(schedules()):
        if index%12==0:
            if index: source.append('}')
            source.append('contract Orders%d is Harness {'%(index//12))
        codes=bytes(x for t,op in model.expand(events)+[(100,'E'),(101,'F')]
                    for x in (t,generate.NAMES.index(op)))
        for mode in ['window','untilSettlement']:
            name=key+'_'+mode
            source.append(f'function test_{name}() external {{ simulate("{name}",{str(mode=="window").lower()},true,hex"{codes.hex()}"); }}')
    source.append('}')
    (Path(where)/'test'/'Orders.t.sol').write_bytes(('\n'.join(source)+'\n').encode())
