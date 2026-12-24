from itertools import product
import unittest

from mechanisms.chapter4.timing_calibration import SEND_BEATS, TimingCalibration


class TimingCalibrationTests(unittest.TestCase):
    def test_motion_retry_and_hold(self):
        t = TimingCalibration()
        for invalid in (True, 0, 9, 1.0):
            self.assertFalse(t.send(invalid))
        for beat, target in zip((1, 4, 6), (3, 6, 8)):
            for wrong in (7, 8, beat + 1):
                self.assertTrue(t.send(wrong))
                t.update(1.04)
                self.assertFalse(t.hit)
                self.assertEqual(t.target, target)
            self.assertTrue(t.send(beat))
            self.assertFalse(t.send(beat))
            t.update(.559)
            self.assertIsNone(t.hit)
            self.assertEqual(t.target, target)
            self.assertFalse(TimingCalibration.from_dict(t.to_dict()).playing)
            t.update(.001)
            self.assertTrue(t.hit)
            clone = TimingCalibration.from_dict(t.to_dict())
            self.assertIn(target, clone.delivered)
            self.assertFalse(clone.playing)
            t.update(.479)
            self.assertTrue(t.playing)
            self.assertFalse(t.confirmed)
            t.update(.001)
            self.assertFalse(t.playing)
        clone.update(0)
        self.assertTrue(clone.confirmed)
        self.assertFalse(clone.can_transfer)
        self.assertTrue(t.confirmed)

    def test_only_one_of_all_three_beat_schedules_confirms(self):
        winners = []
        for beats in product(SEND_BEATS, repeat=3):
            timing = TimingCalibration()
            for beat in beats:
                self.assertTrue(timing.send(beat))
                timing.update(10)
            if timing.confirmed:
                winners.append(beats)
                self.assertFalse(timing.transfer())
                self.assertFalse(timing.send(1))
                timing.confirmation_dialogue_done = True
                self.assertTrue(timing.transfer())
                self.assertFalse(timing.transfer())
        self.assertEqual(winners, [(1, 4, 6)])

    def test_save_validation_and_paused_restore(self):
        data = dict(side="blue", test_signal=1, test_beat=1, plan=[1, 4, 6], sent=[1],
                    preview="test", cursor=5, finished=False, confirmed=False,
                    confirmation_dialogue_done=False, transferred=False, error="")
        for changes, expected in [
            ({}, []), (dict(preview=None, sent=[], cursor=0), []),
            (dict(preview="plan", sent=[1, 4, 6], cursor=5), [3]),
            (dict(preview="plan", sent=[1, 4, 6], cursor=6), [3, 6]),
            (dict(preview="plan", plan=[4], sent=[4], cursor=6), [6]),
        ]:
            clone = TimingCalibration.from_dict(data | changes)
            self.assertEqual(clone.delivered, expected)
            self.assertFalse(clone.playing or clone.confirmed)
            self.assertEqual(TimingCalibration.from_dict(clone.to_dict()), clone)
        for done, sent in ((False, False), (True, False), (True, True)):
            clone = TimingCalibration.from_dict(data | dict(preview="plan", sent=[1, 4, 6],
                cursor=8, finished=True, confirmed=True, confirmation_dialogue_done=done, transferred=sent))
            self.assertTrue(clone.confirmed)
            self.assertEqual(clone.can_transfer, done and not sent)
            self.assertEqual(clone.transferred, sent)
        for changes in ({"side": "red"}, {"test_beat": 9}, {"plan": [1, 1]}, {"sent": [9]},
                        {"preview": "unknown"}, {"cursor": 11}, {"confirmed": True},
                        {"confirmation_dialogue_done": True}, {"transferred": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                TimingCalibration.from_dict(data | changes)
        for invalid in ([1], [3, 3], [8, 6], [3.0]):
            with self.assertRaises(ValueError):
                TimingCalibration.from_dict(TimingCalibration().to_dict() | dict(delivered=invalid))
