"""Experiment invariants independent of the output counts."""
from pathlib import Path
import unittest
from matrix import settings,source_guard,options,folders,ALTERNATE
import sys, tempfile


class Matrix(unittest.TestCase):
    def test_unique_three_way_pairs(self):
        pool=list(settings())
        self.assertEqual(len(set(pool)),270)
        self.assertEqual(len(pool),270)
        groups={(s,p,f,g) for s,p,f,g,w in pool}
        self.assertEqual(len(groups),90)
        for group in groups:
            self.assertEqual({x[-1] for x in pool if x[:-1]==group},{"ABSENT","SAMPLE","OTHER"})

    def test_every_other_input_is_fixed_within_group(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            for case,principal,phone,gate,w in settings():
                paths=options(d,(case,principal,phone,gate,w))
                if w=="ABSENT":
                    self.assertNotIn("witness",paths)
                else:
                    self.assertEqual(paths.pop("witness"),d/(w+".txt"))
                self.assertEqual(paths,options(d,(case,principal,phone,gate,"ABSENT")))
                self.assertEqual("phone" in paths,phone!="MISSING")
                self.assertEqual("principal" in paths,principal!="MISSING")
                self.assertEqual("gate" in paths,gate not in ("MISSING","N/A"))

    def test_no_signed_sample_is_a_gate_case(self):
        self.assertEqual({s for s in folders if s.startswith("R")},{"R0","R1","R1B","R4","R5"})
        for s,p,f,g,w in settings():
            self.assertEqual(g!="N/A",s=="C")

    def test_unknown_checkout_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                source_guard(Path(temp))

    def test_key_alternates_stay_outside_the_target_fixture(self):
        for k,v in ALTERNATE.items():
            self.assertNotEqual(k,v)
        self.assertEqual(set(ALTERNATE),set(folders))
        self.assertEqual((ALTERNATE["R0"],ALTERNATE["R5"],ALTERNATE["C"]),("R5","R0","R0"))
