"""Synthetic tests for the event reader. No transaction inputs or return codes."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reader import read_events, OPEN, APPOINT, VOTE, CONFLICT

def w(n):
    return '0x' + format(n,'064x')
def addr(n):
    return '0x' + format(n,'040x')
P,S,D=w(22),w(23),w(24)
A,B=addr(9),addr(10)
anchor=dict(evaluator=addr(8),parent=P,revision=S,content=D,original=A,eligible=[A,B],instrumented=True)

def ev(i,k,scope,actor,data='0x'):
    return dict(blockNumber='0x21',transactionIndex='0x1',logIndex=hex(i),address=addr(8),
                topics=[k,scope,actor],data=data,removed=False)

def sample():
    return [ev(0,VOTE,P,w(9),w(1)),ev(1,CONFLICT,P,w(9)),ev(2,OPEN,P,S,D),
            ev(3,APPOINT,S,w(9)),ev(4,VOTE,S,w(9),w(1))]

def run(logs=None,**overrides):
    return read_events(anchor|overrides,sample() if logs is None else logs,complete=True)

class EventTests(unittest.TestCase):
    def test_intra_transaction(self):
        self.assertEqual(run()['state'],'ACCEPTED')
        self.assertEqual(run()['position'],[33,1,4])
        self.assertIs(run()['answer'],True)
    def test_early_vote_cannot_be_cured(self):
        x=sample()
        x[3]['logIndex'],x[4]['logIndex']='0x4','0x3'
        self.assertEqual(run(x)['state'],'INCONSISTENT')
    def test_input_order_is_irrelevant(self):
        self.assertEqual(run(list(reversed(sample()))),run())
    def test_no_revised_vote(self):
        self.assertEqual(run(sample()[:-1])['state'],'APPOINTED_NO_ACCEPTANCE')
        self.assertIsNone(run(sample()[:-1])['answer'])
    def test_no_vote_is_still_a_vote(self):
        x=sample()
        x[-1]['data']=w(0)
        self.assertIs(run(x)['answer'],False)
        self.assertEqual(run(x)['state'],'ACCEPTED')
    def test_conflict_does_not_erase_a_vote(self):
        x=sample()+[ev(5,CONFLICT,S,w(9))]
        self.assertEqual(run(x)['state'],'ACCEPTED_THEN_CONFLICT')
        self.assertEqual(run(x)['position'],[33,1,4])
    def test_untrusted_emitter(self):
        x=sample()
        x[-1]['address']=addr(17)
        self.assertEqual(run(x)['state'],'APPOINTED_NO_ACCEPTANCE')
    def test_other_reviewer(self):
        x=sample()
        x[-1]['topics'][2]=w(10)
        self.assertEqual(run(x)['state'],'INCONSISTENT')
    def test_creation_rule(self):
        self.assertEqual(run(eligible=[B])['state'],'INCONSISTENT')
    def test_wrong_revision(self):
        self.assertEqual(run(revision=w(30))['state'],'INCONSISTENT')
        self.assertEqual(run(content=w(31))['state'],'INCONSISTENT')
    def test_missing_record_or_duplicate(self):
        x=sample()
        self.assertEqual(run(x[:3]+x[4:])['state'],'INCONSISTENT')
        self.assertEqual(run(x+[x[4]])['state'],'INCONSISTENT')
    def test_non_boolean(self):
        x=sample()
        x[-1]['data']=w(2)
        self.assertEqual(run(x)['state'],'INCONSISTENT')
    def test_missing_position_or_removed(self):
        x=sample()
        x[-1]['removed']=True
        self.assertEqual(run(x)['state'],'INDETERMINATE')
        self.assertEqual(read_events(anchor,sample(),complete=False)['state'],'INDETERMINATE')
        x=sample()
        del x[2]['transactionIndex']
        self.assertEqual(run(x)['state'],'INDETERMINATE')
    def test_legacy_does_not_speak_for_acceptance(self):
        self.assertEqual(run([s for s in sample() if s['topics'][0]!=VOTE],instrumented=False)['state'],'UNOBSERVABLE')
    def test_multiple_acceptances(self):
        self.assertEqual(run(sample()+[ev(5,VOTE,S,w(9),w(1))])['state'],'INCONSISTENT')
    def test_real_order_requires_consistent_positions(self):
        x=sample()
        x[3]['transactionIndex']='0x5'
        self.assertEqual(run(x)['state'],'INCONSISTENT')

if __name__=='__main__':
    unittest.main()
