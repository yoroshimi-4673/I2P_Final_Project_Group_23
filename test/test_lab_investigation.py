from itertools import permutations
import unittest

from mechanisms.chapter4.lab_investigation import INVESTIGATIONS, PALM, LabInvestigation


class LabInvestigationTests(unittest.TestCase):
    def test_all_orders_unlock_one_palm_reading(self):
        for order in permutations(INVESTIGATIONS):
            with self.subTest(order=order):
                lab = LabInvestigation()
                for key in order:
                    self.assertFalse(lab.inspect(PALM))
                    self.assertTrue(lab.inspect(key))
                    before = lab.to_dict()
                    self.assertTrue(lab.inspect(key))
                    self.assertEqual(lab.to_dict(), before)
                self.assertTrue(lab.inspect(PALM))
                self.assertFalse(lab.inspect(PALM))
                self.assertEqual(LabInvestigation.from_dict(lab.to_dict()), lab)

    def test_rejects_invalid_saved_progress(self):
        for data in ({}, {"seen": [PALM], "palm_read": False},
                     {"seen": ["c_notes", "c_notes"], "palm_read": False},
                     {"seen": [], "palm_read": True}, {"seen": [], "palm_read": 1}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                LabInvestigation.from_dict(data)
