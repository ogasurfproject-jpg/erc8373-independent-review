"""Regression checks for the published records. Requires only the standard library."""
import unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare

class Cases(unittest.TestCase):
    def setUp(self):
        self.r,self.calls=compare.load()
    def test_coverage(self):
        self.assertEqual(len(self.r),316)
        self.assertEqual(set(self.calls),set(self.r))
        self.assertTrue(all(len(compare.per_policy(self.r,p))==158 for p in compare.MODES))
    def test_recheck_proposed_pairs(self):
        for p in compare.MODES:
            one=compare.per_policy(self.r,p)
            for a,b,verdict,ends in [('H4','H13',True,['C97','F101']),('H5','H14',False,['R97','F101'])]:
                self.assertEqual(one[a]['logs'],one[b]['logs'])
                self.assertEqual(len(one[a]['logs']),9)
                self.assertIs(compare.revised_vote(one[a]),verdict)
                self.assertEqual([one[k]['outcome'] for k in (a,b)],ends)
                self.assertEqual(one[a]['balances']==one[b]['balances'],not verdict)
    def test_expired_is_not_a_transfer(self):
        for p in compare.MODES:
            s=self.calls['H14/'+p]
            self.assertEqual([(a[0],a[2],a[7],a[8:]) for a in s[-3:]],
                [(100,'EXPIRED',2,[0,0,100]),(100,'OBSERVE',2,[0,0,100]),(101,'REFUND',5,[100,0,0])])
    def test_authority_within_a_tick(self):
        for p in compare.MODES:
            one=compare.per_policy(self.r,p)
            a,b=one['H32'],one['H33']
            self.assertEqual(compare.revised_vote(a),compare.revised_vote(b))
            self.assertEqual(a['outcome'],'C95')
            self.assertEqual(b['outcome'],'C95' if p=='window' else 'F101')
            self.assertEqual(a['logs']==b['logs'],p=='window')
    def test_only_one_ambiguous_terminal_kind_with_balances(self):
        for p in compare.MODES:
            one=compare.per_policy(self.r,p)
            g=compare.partitions(one,True)
            self.assertEqual(len(g),82)
            ambiguous=[sorted(items) for items in g if len({one[x]['outcome'][0] for x in items})>1]
            self.assertEqual(ambiguous,[['H14','H5']])
    def test_three_completion_times(self):
        for p in compare.MODES:
            one=compare.per_policy(self.r,p)
            trio=[one[x] for x in ('H12','H4','H36')]
            self.assertEqual([x['outcome'] for x in trio],['C95','C97','C99'])
            self.assertTrue(all(x['logs']==trio[0]['logs'] and x['balances']==trio[0]['balances'] for x in trio))
    def test_different_first_opportunity(self):
        for p in compare.MODES:
            self.assertEqual(compare.decisions(self.calls['H12/'+p])[:2],[(94,'WAIT'),(95,'COMPLETE')])
            self.assertEqual(compare.decisions(self.calls['H32/'+p])[0],(95,'COMPLETE'))
    def test_negative_controls(self):
        one=compare.per_policy(self.r,'window')
        self.assertEqual(compare.observable(one['H5'],True),compare.observable(one['H14'],True))
        one['H14']['logs'][-1]['logIndex']='0xff'
        self.assertNotEqual(compare.observable(one['H5'],True),compare.observable(one['H14'],True))
        rows=self.calls['H14/window']
        rows[-3][2]='REFUND'
        with self.assertRaises(ValueError):
            compare.decisions(rows)

if __name__=='__main__':
    unittest.main()
