"""Counterfactuals use an abstract evaluator with no file or network access."""
import copy
import unittest
from dependence import ablate, projection, statuses
from matrix import CLAIMS


class DependenceTests(unittest.TestCase):
    def test_only_time_is_removed(self):
        item={"revocation":{"signed":True,"time":"t","time_witnessed":True,"witnessed_at":"s"},
              "sink":{"head":{"signed":False},"rows":[{"n":1}]}}
        before=copy.deepcopy(item)
        out=ablate(item)
        self.assertEqual(item,before)
        self.assertEqual(out,{"revocation":{"signed":True,"time":"t","time_witnessed":False},"sink":item["sink"]})

    def test_no_counterfactual_without_a_bound(self):
        with self.assertRaises(ValueError):
            ablate({"revocation":{"time_witnessed":False}})

    def test_claim_order_is_explicit(self):
        vals=dict(zip(CLAIMS,["a","b","c"]))
        self.assertEqual(statuses({q:{"status":vals[q]} for q in reversed(CLAIMS)}),("a","b","c"))

    def test_conflicting_principal_does_not_change_claim_two(self):
        base={n:dict(status="ESTABLISHED",findings=[]) for n in CLAIMS}
        a=projection(base,{"principal":"conflict","phone":"match"})
        self.assertEqual(statuses(a),("NOT_ESTABLISHED","ESTABLISHED","ESTABLISHED"))

    def test_phone_conflict_never_conceals_a_negative_observation(self):
        base={n:dict(status="ESTABLISHED",findings=[]) for n in CLAIMS}
        base[CLAIMS[2]]=dict(status="CONTRADICTED",findings=["effect_after_revocation"])
        old=copy.deepcopy(base)
        a=projection(base,{"phone":"conflict","principal":"match"})
        self.assertEqual(statuses(a),("NOT_ESTABLISHED","NOT_ESTABLISHED","CONTRADICTED"))
        self.assertEqual(a[CLAIMS[2]]["findings"],["effect_after_revocation","phone_key_conflict"])
        self.assertEqual(old,base)
