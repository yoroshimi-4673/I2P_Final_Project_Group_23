import unittest
from itertools import permutations

from mechanisms.chapter4.memory_doors import MEMORIES, MemoryDoors


class MemoryDoorTests(unittest.TestCase):
    def test_every_order_and_replay(self):
        for order in permutations(MEMORIES):
            with self.subTest(order=order):
                doors = MemoryDoors()
                for index, key in enumerate(order):
                    self.assertTrue(doors.open_memory(key))
                    self.assertFalse(doors.is_viewed(key))
                    self.assertFalse(doors.open_memory(key))
                    self.assertFalse(doors.can_continue())
                    self.assertTrue(doors.complete_memory(key))
                    self.assertEqual(len(doors.viewed_memories), index + 1)
                self.assertTrue(doors.can_continue())
                self.assertTrue(doors.open_memory(order[-1]))
                self.assertTrue(doors.complete_memory(order[-1]))
                self.assertEqual(len(doors.viewed_memories), 3)
                self.assertTrue(doors.start_link())
                self.assertFalse(doors.start_link())
                self.assertTrue(doors.complete_link())
                self.assertFalse(doors.complete_link())

    def test_invalid_and_partial_progress(self):
        doors = MemoryDoors()
        for key in ("invalid", None, []):
            self.assertFalse(doors.open_memory(key))
        self.assertFalse(doors.complete_memory("T-3"))
        self.assertTrue(doors.open_memory("T+0"))
        self.assertFalse(doors.complete_memory("T-3"))
        self.assertTrue(doors.complete_memory("T+0"))
        self.assertTrue(doors.open_memory("T+7"))
        restored = MemoryDoors.from_dict(doors.to_dict())
        self.assertEqual(restored.viewed_memories, {"T+0"})
        self.assertEqual(restored.active_memory, "T+7")
        self.assertFalse(restored.can_continue())
        with self.assertRaises(ValueError):
            MemoryDoors.from_dict(dict(doors.to_dict(), link_started=True))
