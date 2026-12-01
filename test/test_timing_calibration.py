from itertools import combinations
import unittest

from mechanisms.chapter4.timing_calibration import SEND_BEATS, TimingCalibration


class TimingCalibrationTests(unittest.TestCase):
    def test_test_signal_and_independent_schedule(self):
        timing = TimingCalibration()
        self.assertEqual((timing.side, timing.test_beat, timing.test_signal, timing.plan),
                         ("violet", 1, None, []))
        self.assertFalse(timing.select_side("red"))
        self.assertFalse(timing.select_test_beat(9))
        self.assertFalse(timing.select_test_beat(True))
        for beat in (8, 1, 4):
            self.assertTrue(timing.toggle_plan_beat(beat))
        self.assertEqual(timing.plan, [1, 4, 8])
        self.assertFalse(timing.toggle_plan_beat(5))
        self.assertIn("只能排三個", timing.error)
        timing.toggle_plan_beat(4)
        timing.select_test_beat(8)
        timing.send_test()
        self.assertEqual(timing.plan, [1, 8])
        timing.select_side("blue")
        self.assertTrue(timing.step())
        self.assertEqual((timing.cursor, timing.sent, timing.length), (1, [8], 10))
        timing.play("test")
        timing.update(.59)
        self.assertEqual(timing.cursor, 1)
        timing.update(1.21)
        self.assertEqual(timing.cursor, 4)
        timing.select_side("violet")
        timing.update(12)
        self.assertEqual(timing.cursor, 4)
        timing.select_side("blue")
        timing.play("test")
        self.assertEqual(timing.cursor, 4)
        timing.update(6)
        self.assertEqual(timing.cursor, 10)
        self.assertFalse(timing.confirmed)
        timing.play("plan")
        self.assertEqual((timing.cursor, timing.sent), (0, [1, 8]))
        timing.step()
        self.assertFalse(timing.playing)
        self.assertEqual(timing.cursor, 1)
        timing.select_side("violet")
        timing.toggle_plan_beat(8)
        self.assertIsNone(timing.preview)
        timing.select_side("blue")
        self.assertTrue(timing.play("plan"))
        self.assertEqual(timing.sent, [1])

    def test_only_one_of_all_three_beat_schedules_confirms(self):
        winners = []
        for beats in combinations(SEND_BEATS, 3):
            timing = TimingCalibration()
            for beat in beats:
                timing.toggle_plan_beat(beat)
            timing.select_side("blue")
            timing.play("plan")
            timing.update(10)
            self.assertTrue(timing.finished)
            self.assertEqual(timing.plan, list(beats))
            if beats == (1, 4, 7):
                self.assertEqual(timing.matched_windows(), (3, 6))
                self.assertEqual(timing.cursor, 9)
            if timing.confirmed:
                winners.append(beats)
                self.assertFalse(timing.transfer())
                self.assertFalse(timing.play("plan"))
                timing.select_side("violet")
                self.assertFalse(timing.toggle_plan_beat(6))
                timing.select_side("blue")
                timing.confirmation_dialogue_done = True
                self.assertTrue(timing.transfer())
                self.assertFalse(timing.transfer())
        self.assertEqual(winners, [(1, 4, 6)])

    def test_save_validation_and_paused_restore(self):
        timing = TimingCalibration(side="blue")
        self.assertFalse(timing.play("plan"))
        self.assertFalse(timing.play("test"))
        timing.test_signal = 1
        timing.play("test")
        timing.update(3.0)
        self.assertEqual(timing.matched_windows(), (3,))
        clone = TimingCalibration.from_dict(timing.to_dict())
        self.assertEqual(clone.to_dict(), timing.to_dict())
        self.assertFalse(clone.playing)
        self.assertFalse(clone.confirmed)
        for changes in ({"side": "red"}, {"test_beat": 9}, {"plan": [1, 1]}, {"sent": [9]},
                        {"preview": "unknown"}, {"cursor": 11}, {"confirmed": True},
                        {"confirmation_dialogue_done": True}, {"transferred": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                TimingCalibration.from_dict(timing.to_dict() | changes)
