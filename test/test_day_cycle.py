import unittest

from managers.day_cycle import ACTIVITIES, EMBLEMS, DayCycle


class DayCycleTests(unittest.TestCase):
    def test_activities_and_daily_reset(self):
        day = DayCycle()
        initial_objects = day.daily_objects
        self.assertFalse(day.mark("wood"))
        for index, obj in enumerate(ACTIVITIES):
            self.assertEqual([key for key in ACTIVITIES if day.available(key)], [obj])
            self.assertFalse(day.finish_activity(ACTIVITIES[(index + 1) % len(ACTIVITIES)]))
            self.assertTrue(day.finish_activity(obj))
            self.assertFalse(day.finish_activity(obj))
        self.assertIn("蠟屑", day.daily_objects["b_draw"])
        self.assertIn("已填寫", day.daily_objects["b_diary"])
        self.assertFalse(day.next_day())
        self.assertEqual(day.daily_objects, initial_objects)
        self.assertEqual((day.loop, day.activity), (1, 0))

    def test_marks_retry_and_verify(self):
        day = DayCycle()
        day.next_day()
        for _ in range(3):
            self.assertTrue(day.mark("wax"))
            self.assertTrue(day.available("b_chair"))
            self.assertFalse(day.next_day())
            self.assertFalse(day.paper_mark)
            self.assertFalse(day.verified)
        self.assertTrue(day.mark("wood"))
        self.assertFalse(day.verified)
        self.assertTrue(day.mark("wax"))
        self.assertTrue(day.wood_mark)
        day = DayCycle.from_dict(day.to_dict())
        self.assertFalse(day.next_day())
        self.assertTrue(day.wood_mark)
        self.assertTrue(day.mark("wood"))
        self.assertTrue(day.next_day())
        self.assertTrue(day.verified)
        self.assertFalse(day.paper_mark)
        self.assertFalse(day.next_day())
        self.assertTrue(day.wood_mark)

    def test_only_three_emblems_and_prefix_survives_mistakes(self):
        day = DayCycle()
        day.next_day()
        day.mark("wood")
        day.next_day()
        self.assertIsNone(day.imprint("book"))
        day.linked = True
        self.assertIsNone(day.imprint("diary"))
        for index, (correct, wrong) in enumerate(zip(EMBLEMS, ("draw", "book", "meal"))):
            self.assertFalse(day.imprint(wrong))
            self.assertEqual(day.prefix, list(EMBLEMS[:index]))
            self.assertTrue(day.imprint(correct))
        self.assertTrue(day.complete)
        self.assertIsNone(day.imprint("draw"))
        day.next_day()
        self.assertEqual(day.prefix, list(EMBLEMS))
