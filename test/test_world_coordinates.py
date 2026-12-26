import unittest

from mechanisms.chapter4.world_coordinates import WorldCoordinates


class WorldCoordinatesTests(unittest.TestCase):
    def test_initial_draft_and_legal_submissions(self):
        state = WorldCoordinates()
        self.assertEqual(state.coordinate, "099")
        self.assertIsNone(state.submit())
        self.assertFalse(state.turn_digit(0, 1))
        state.intro_completed = True
        self.assertIsNone(state.submit())
        self.assertEqual(state.coordinate, "099")
        self.assertTrue(state.can_return())
        self.assertFalse(state.turn_digit(3, 1))
        self.assertFalse(state.turn_digit(1, True))
        self.assertTrue(state.turn_digit(0, -1))
        self.assertTrue(state.turn_digit(2, 1))
        self.assertEqual(state.coordinate, "990")
        winners = set()
        for index in range(1000):
            candidate = f"{index:03d}"
            branch = WorldCoordinates(list(map(int, candidate)), True)
            if coordinate := branch.submit():
                winners.add(coordinate)
                self.assertIsNone(branch.submit())
                self.assertFalse(branch.turn_digit(0, -1))
                self.assertFalse(branch.can_return())
            else:
                self.assertTrue(branch.can_return())
                self.assertEqual(branch.coordinate, candidate)
            self.assertEqual(WorldCoordinates.from_dict(branch.to_dict()), branch)
        self.assertEqual(winners, {"101", "000"})

    def test_invalid_saved_progress(self):
        for change in ({"digits": [1]}, {"digits": [1, 0, True]}, {"digits": [0, 9, 10]},
                       {"submitted_coordinate": "999"},
                       {"digits": [1, 0, 1], "submitted_coordinate": "101"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                WorldCoordinates.from_dict(WorldCoordinates().to_dict() | change)
