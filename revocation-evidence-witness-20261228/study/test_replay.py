import unittest
from itertools import product
from matrix import CLAIMS
from replay import extract, delta, previous_key, compare_prior, summarize_groups


class OutputTests(unittest.TestCase):
    def test_refusals_do_not_have_claim_results(self):
        rec={"exit":2,"body":{"refused":"unverified"}}
        row=extract(("R5","MATCH","MATCH","N/A","OTHER"),rec)
        self.assertEqual(row["refused"],"unverified")
        for field in (*CLAIMS,"anchor_row","covered","witness_key","time_witnessed"):
            self.assertIsNone(row[field])

    def test_explicit_unknowns_are_different_from_no_verdict(self):
        rec={"exit":0,"body":{"result":{n:{"status":"NOT_ESTABLISHED","findings":["a","b"]} for n in CLAIMS},
          "keys":{"witness":"no signed head"},"time_evidence":{"witness":None},
          "derived_input":{"revocation":{"time_witnessed":False}}}}
        row=extract(("A","MATCH","MATCH","N/A","SAMPLE"),rec)
        self.assertEqual(row[CLAIMS[0]],"NOT_ESTABLISHED")
        self.assertEqual(row["findings_"+CLAIMS[0]],"a|b")
        self.assertIsNone(row["anchor_row"])
        self.assertIs(row["time_witnessed"],False)

    def test_change_in_reasons_alone_does_not_change_status(self):
        first={c:{"status":"NOT_ESTABLISHED","findings":["a"]} for c in CLAIMS}
        last={c:{"status":"NOT_ESTABLISHED","findings":["a","b"]} for c in CLAIMS}
        self.assertEqual(delta(first,last,"status"),[0,0,0])
        self.assertEqual(delta(first,last,"findings"),[1,1,1])

    def test_previous_matrix_selects_only_omitted_witness_for_c(self):
        key=previous_key(dict(fixture="C",principal="DIFFERENT",phone="MISSING",gate="MATCH",witness="N/A"))
        self.assertEqual(key,("C","DIFFERENT","MISSING","MATCH","ABSENT"))

    def test_a_missing_old_row_cannot_pass(self):
        with self.assertRaises((KeyError,ValueError)):
            compare_prior({})

    def test_partial_group_is_not_a_result(self):
        with self.assertRaises((KeyError,ValueError)):
            summarize_groups({})


if __name__ == "__main__":
    unittest.main()
