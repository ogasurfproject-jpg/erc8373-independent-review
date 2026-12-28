"""Keep the offline view aligned with the actual CLI and model records."""
import csv
import json
import unittest
from matrix import HERE, CLAIMS


def load_csv(name):
    with (HERE/"results"/name).open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


class Display(unittest.TestCase):
    def test_all_displayed_results_have_a_source(self):
        source=(HERE/"report.html").read_text(encoding="utf-8")
        data=json.loads(source.split('<script id="rows" type="application/json">')[1].split("</script>")[0])
        matrix=load_csv("matrix.csv")
        model=load_csv("dependence.csv")
        details=json.loads((HERE/"results"/"diagnostics.json").read_bytes())
        self.assertEqual(len(data),45)
        self.assertEqual(len(details),45)
        self.assertEqual(len(model),45)
        self.assertEqual(len(matrix),270)
        for d in details:
            label=(d["fixture"],d["principal_pin"],d["phone_pin"])
            group=data["/".join(label)]
            self.assertEqual(group["diag"],d)
            def belongs(r):
                return tuple(r[k] for k in ("fixture","principal","phone"))==label
            match,omitted,different=filter(belongs,matrix)
            self.assertEqual([x["witness"] for x in [match,omitted,different]], ["SAMPLE","ABSENT","OTHER"])
            self.assertEqual(group["rows"][2],different["refused"])
            what_if,=filter(belongs,model)
            for pos,r,prefix in [(0,match,""),(1,omitted,""),(3,what_if,"without_bound_")]:
                for k,c in enumerate(CLAIMS):
                    self.assertEqual(group["rows"][pos][k],[r[prefix+c],r[prefix+"findings_"+c]])
