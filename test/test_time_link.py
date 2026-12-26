import unittest

from mechanisms.chapter4.time_link import ERAS, TimeLink


class TimeLinkTests(unittest.TestCase):
    def test_eras_and_causal_actions(self):
        link = TimeLink()
        self.assertEqual((link.era, link.carved, link.rubbed, link.queued, link.received),
                         ("past", False, False, False, False))
        for era in ERAS:
            self.assertTrue(link.select_era(era))
            self.assertEqual(link.era, era)
        self.assertFalse(link.select_era("invalid"))
        self.assertIsNone(link.available_action())
        self.assertFalse(link.perform_action("reply"))
        link.select_era("present")
        self.assertFalse(link.perform_action("rub"))
        self.assertFalse(link.perform_action("carve"))
        for era, action in zip(ERAS, ("carve", "rub", "reply"), strict=True):
            link.select_era(era)
            self.assertEqual(link.available_action(), action)
            self.assertTrue(link.perform_action(action))
            saved = link.to_dict()
            self.assertFalse(link.perform_action(action))
            self.assertFalse(link.perform_action(None))
            self.assertEqual(link.to_dict(), saved)
            self.assertEqual(TimeLink.from_dict(saved), link)
        self.assertTrue(link.queued)
        self.assertFalse(link.received)
        self.assertFalse(link.perform_action("receive"))
        self.assertFalse(link.select_era("past"))

    def test_rejects_malformed_and_out_of_order_state(self):
        base = TimeLink().to_dict()
        for change in ({"era": "T0"}, {"carved": 1}, {"rubbed": True}, {"queued": True},
                       {"received": True}, {"carved": True, "rubbed": True, "received": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                TimeLink.from_dict(base | change)
