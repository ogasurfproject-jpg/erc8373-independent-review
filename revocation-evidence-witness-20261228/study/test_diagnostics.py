"""Policy tests. Integration and byte-level checks live in replay.py."""
import json
import unittest
from diagnostics import classify, diagnostic

W = dict(has_head=True, supplied="well_formed", pin_verifies=False,
         bundled_verifies=True, same_key=False, bound_snapshot=True)
O = dict(witness=W, statement="bound", phone_valid=True,
         denied_new=[6, 7], denied_open=[8], later_rows=[4])
REASON = "witness-head.json: signature doesn't verify"


def trial(obs=O, principal="MATCH", phone="MATCH"):
    return diagnostic(2, REASON, obs, principal, phone)


class KeySeparation(unittest.TestCase):
    def test_conflict_has_positive_evidence_for_internal_consistency(self):
        self.assertEqual(classify(W), "KEY_CONFLICT")

    def test_signature_error_cannot_identify_the_key_by_itself(self):
        for change in [dict(bundled_verifies=None, same_key=None), dict(bundled_verifies=False),
                       dict(bundled_verifies=False, same_key=True)]:
            with self.subTest(change=change):
                self.assertEqual(classify({**W, **change}), "UNRESOLVED")

    def test_snapshot_and_pin_errors_are_distinct(self):
        self.assertEqual(classify(dict(W, bound_snapshot=False)), "SNAPSHOT_MISMATCH")
        self.assertEqual(classify(dict(W, supplied="malformed")), "MALFORMED_PIN")
        self.assertEqual(classify(dict(W, has_head=False)), "NO_SIGNED_HEAD")

    def test_an_omission_is_not_a_conflict(self):
        self.assertEqual(classify(dict(W, supplied="absent",pin_verifies=None)), "NO_PIN")

    def test_checked_head_can_be_independent_of_bundled_key(self):
        self.assertEqual(classify(dict(W,pin_verifies=True, bundled_verifies=False)), "VERIFIED_PIN")

    def test_missing_key_or_failed_internal_checks_get_no_projection(self):
        for change in [dict(bundled_verifies=False),dict(bundled_verifies=None),dict(bound_snapshot=False),
                       dict(same_key=True),dict(supplied="malformed"),dict(supplied="absent"),
                       dict(pin_verifies=True),dict(has_head=False)]:
            with self.subTest(change=change):
                self.assertIsNone(trial(dict(O,witness={**W,**change})))

    def test_no_projection_on_other_outcomes(self):
        for action in [(0,REASON), (1,REASON), (2,"different reason")]:
            with self.subTest(action=action):
                self.assertIsNone(diagnostic(*action, O, "MATCH","MATCH"))
        self.assertIsNone(trial(dict(O,phone_valid=False)))

    def test_r5_emits_an_observation_without_changing_the_exit(self):
        row = trial()
        self.assertEqual((row["exit"],row["decision"],row["trusted_witness_time"]), (2,"REFUSED",False))
        self.assertEqual(row["witness"], {"source":"untrusted_snapshot","later_rows":[4]})
        self.assertEqual(row["statement"], "bound")
        self.assertEqual(row["phone_log"], {"denied_new":[6,7],"denied_open":[8]})
        for term in ["ESTABLISHED","CONTRADICTED",'"result"','"status"']:
            self.assertNotIn(term, json.dumps(row))

    def test_silence_has_no_authority(self):
        row = trial(dict(O,later_rows=[]))
        self.assertEqual(row["witness"], {"source":"untrusted_snapshot","later_rows":[]})
        self.assertEqual(row["decision"],"REFUSED")

    def test_pin_dependencies(self):
        for state in ["MISSING","DIFFERENT"]:
            self.assertIsNone(trial(phone=state)["phone_log"])
            self.assertIsNone(trial(phone=state)["statement"])
            self.assertIsNone(trial(principal=state)["statement"])
            self.assertEqual(trial(principal=state)["phone_log"]["denied_open"],[8])

    def test_preserve_the_original_objection(self):
        for reason in ("unsigned","different_signer","statement_time_mismatch"):
            self.assertEqual(trial(dict(O,statement=reason))["statement"], reason)


if __name__ == "__main__":
    unittest.main()
