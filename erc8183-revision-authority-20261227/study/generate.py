"""Translate only the scheduled stimuli to Solidity. No expected results enter the EVM."""
from pathlib import Path
import re
import model
NAMES='- Y0 N0 Y1 N1 YB NB PP PC PX P0 C0 PA CA PB CB XA CX S E F'.split()

def generate(where):
    text=['// SPDX-License-Identifier: MIT','pragma solidity ^0.8.24;',
          'import {Harness} from "./Harness.t.sol";','contract Matrix is Harness {']
    for key,rule,events,*_ in model.definitions():
        if not re.fullmatch(r'H\d+',key) or rule not in ('allow','replace'):
            raise ValueError('unsupported case')
        wire=bytes(x for t,o in model.expand(events)+[(100,'E'),(101,'F')] for x in (t,NAMES.index(o)))
        for policy in ['window','untilSettlement']:
            name=key+'_'+policy
            text.append(f'function test_{name}() external {{ simulate("{name}",{str(policy=="window").lower()},{str(rule=="allow").lower()},hex"{wire.hex()}"); }}')
    text.append('}')
    (Path(where)/'test'/'Matrix.t.sol').write_bytes(('\n'.join(text)+'\n').encode())
