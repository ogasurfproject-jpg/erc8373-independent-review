"""Additional ordered-call controls, defined after the main H1-H36 matrix."""
from collections import Counter
import unittest
import orders

class OrderedCalls(unittest.TestCase):
    def test_all_linear_orders(self):
        cases = list(orders.schedules())
        self.assertEqual(len(cases),122)
        self.assertEqual(len({key for key,_ in cases}),122)
        self.assertEqual(len({events for _,events in cases}),122)
        for key,events in cases[:120]:
            self.assertEqual(sorted(events.split(',')[2].split()[1:]), sorted('PP PC PA CA Y1'.split()))
        # There are 2! x 2! appointment sequences with five places to insert the vote.
        # Only the last place in each sequence records an authorized vote.
        self.assertEqual(Counter(orders.classify(s) for _,s in cases[:120]),
                         {('A','C97'):4,('A','F101'):16,('D','F101'):100})
    def test_same_tick_does_not_imply_retroactive_validity(self):
        self.assertEqual(orders.classify('85 Y0,89 N0,90 PP PC PA Y1 CA,97 S'),('A','F101'))
        self.assertEqual(orders.classify('85 Y0,89 N0,90 PP PC PA CA Y1,97 S'),('A','C97'))
        cases=dict(orders.schedules())
        self.assertEqual(orders.classify(cases['T1']), ('A','C97'))
        self.assertEqual(orders.classify(cases['T2']), ('A','F101'))

if __name__ == '__main__':
    unittest.main()
