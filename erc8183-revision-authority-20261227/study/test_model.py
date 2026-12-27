"""Checks committed before implementing the proposed evaluation policy."""
import unittest
from pathlib import Path
import model

def rows():
    return [s.split('|') for s in Path(__file__).with_name('cases.txt').read_text(encoding='utf8').splitlines()
            if s and not s.startswith('#')]

class RevisionTests(unittest.TestCase):
    def test_all_precommitted_results(self):
        seen = set()
        for key, rule, events, appointment, window, until, note in rows():
            self.assertNotIn(key, seen)
            seen.add(key)
            for cutoff, expected in [(True,window),(False,until)]:
                with self.subTest(key=key,rule=rule,cutoff=cutoff):
                    obs = model.evaluate(rule, events, cutoff)
                    self.assertEqual(obs['outcome'], expected)
                    self.assertEqual(obs['appointment'], appointment)
                    self.assertEqual(obs['beforeRefund'], [0,0,100] if expected=='F101' else obs['balances'])
                    self.assertEqual(obs['balances'], [0,100,0] if expected[0]=='C' else [100,0,0])
                    self.assertEqual(obs['transfers'], 1)
                    self.assertEqual(obs['originalConflict'], key not in ('H28','H29') or (key=='H29' and not cutoff))
        self.assertEqual(len(seen),36)
    def test_timelines(self):
        samples = {k:model.evaluate(r,e,True) for k,r,e,*_ in rows()}
        for key, outcome in [('H1','NO_ROUND'), ('H2','NO_MANDATE'), ('H3','NO_MANDATE'),
                             ('H4','ACCEPT'),('H7','OTHER_ACTOR'),('H10','STALE_ROUND'),
                             ('H15','TOO_LATE'),('H18','NO_MANDATE')]:
            self.assertIn(outcome, [s[2] for s in samples[key]['steps']], key)
        self.assertEqual([s[2] for s in samples['H12']['steps'] if s[1]=='S'], ['WAIT','COMPLETE'])
        self.assertEqual([s[2] for s in samples['H16']['steps'] if s[1]=='PP'], ['TOO_LATE'])
        self.assertEqual([s[2] for s in samples['H20']['steps'] if s[1]=='S'], ['VOID'])
        self.assertEqual(samples['H12']['acceptedAt'],90)
        self.assertEqual(samples['H18']['acceptedAt'],0)
    def test_rejections_and_expiry_preserve_different_histories(self):
        x={k:model.evaluate(r,e,True) for k,r,e,*_ in rows()}
        self.assertEqual(x['H2']['balances'],x['H5']['balances'])
        self.assertNotEqual(x['H2']['outcome'],x['H5']['outcome'])
        self.assertNotEqual(x['H1']['appointment'],x['H2']['appointment'])
        self.assertEqual(x['H1']['outcome'],x['H2']['outcome'])
if __name__=='__main__':
    unittest.main()
