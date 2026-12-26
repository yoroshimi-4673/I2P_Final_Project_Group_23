from itertools import permutations
import unittest

from mechanisms.chapter4.zero_investigation import CLUES, ZeroInvestigation


class ZeroInvestigationTests(unittest.TestCase):
    def test_all_orders_and_photo_phase(self):
        for order in permutations((*CLUES, "d_photo")):
            state = ZeroInvestigation()
            for clue in order:
                self.assertFalse(state.can_open())
                self.assertTrue(state.inspect(clue))
                if clue == "d_photo":
                    self.assertEqual(state.photo_side, "front")
                    self.assertFalse(state.finish_photo())
                    self.assertTrue(state.flip_photo())
                    self.assertEqual(state.photo_phase, "playing")
                    self.assertEqual(ZeroInvestigation.from_dict(state.to_dict()), state)
                    self.assertFalse(state.flip_photo())
                    self.assertTrue(state.finish_photo())
                    self.assertFalse(state.finish_photo())
                    self.assertTrue(state.flip_photo())
                    self.assertTrue(state.flip_photo())
            self.assertTrue(state.can_open())
            self.assertTrue(state.inspect("d_door"))
            self.assertTrue(state.open_door())
            self.assertFalse(state.open_door())
            self.assertFalse(state.inspect("d_clock"))
            self.assertEqual(ZeroInvestigation.from_dict(state.to_dict()), state)

    def test_invalid_saved_progress(self):
        for change in ({"seen": ["d_clock", "d_clock"]}, {"photo_side": "back"},
                       {"photo_phase": "playing"}, {"door_opened": True},
                       {"silence": 1.0}, {"silence": float("nan")}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                ZeroInvestigation.from_dict(ZeroInvestigation().to_dict() | change)
