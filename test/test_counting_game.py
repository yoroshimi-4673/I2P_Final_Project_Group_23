import unittest
from dataclasses import asdict
from unittest.mock import Mock

from mechanisms.chapter3.counting_game import CountingGame, NUMBERS, STEP_SECONDS


class CountingGameTests(unittest.TestCase):
    def test_initial_phase_and_sequential_animation(self):
        game = CountingGame()
        self.assertEqual((game.number, game.remaining, game.phase), (85, 15, "waiting"))
        for invalid in (0, 4, -1, True, "2"):
            self.assertFalse(game.submit(invalid))
        self.assertTrue(game.submit(3))
        self.assertFalse(game.submit(1))
        roll = Mock(return_value=2)
        for number in (86, 88, 89):
            self.assertIsNone(game.update(STEP_SECONDS, roll=roll))
            self.assertEqual((game.number, game.remaining), (number, 100 - number))
        roll.assert_called_once_with(1, 3)
        self.assertEqual(game.phase, "nian")
        self.assertFalse(game.submit(2))
        game.update(STEP_SECONDS, roll=roll)
        self.assertEqual((game.number, game.phase), (90, "nian"))
        game.update(STEP_SECONDS, roll=roll)
        self.assertEqual((game.number, game.phase), (91, "waiting"))

    def test_winning_strategy_against_every_legal_nian_count(self):
        def verify(game, amount):
            for nian in (1, 2, 3):
                clone = CountingGame.from_save(asdict(game))
                self.assertTrue(clone.submit(amount))
                result = clone.update(10, roll=lambda _lo, _hi: nian)
                if result:
                    self.assertEqual(result, "scene_19")
                    self.assertEqual((clone.number, clone.remaining), (99, 1))
                    self.assertEqual(clone.update(10), None)
                    self.assertEqual([n for _, n in clone.history], list(NUMBERS[:-1]))
                else:
                    verify(clone, 4 - nian)
        verify(CountingGame(), 1)

    def test_player_stops_at_99_before_scene_19(self):
        game = CountingGame(96, history=[["player", n] for n in NUMBERS if n <= 96])
        self.assertTrue(game.submit(3))
        self.assertIsNone(game.update(STEP_SECONDS))
        self.assertEqual(game.number, 98)
        self.assertEqual(game.update(STEP_SECONDS), "scene_19")
        self.assertEqual(game.number, 99)
        self.assertNotIn(["player", 100], game.history)

    def test_nian_failure_and_validated_animation_restore(self):
        game = CountingGame(98, history=[["nian", n] for n in NUMBERS if n <= 98])
        self.assertFalse(game.submit(3))
        self.assertTrue(game.submit(1))
        game.update(STEP_SECONDS, roll=lambda _lo, _hi: 3)
        self.assertEqual((game.number, game.queue, game.phase), (99, [100], "nian"))
        clone = CountingGame.from_save(asdict(game))
        self.assertIsNone(clone.update(STEP_SECONDS / 2))
        self.assertEqual(clone.update(STEP_SECONDS / 2), "failed")
        self.assertEqual((clone.number, clone.history[-1]), (100, ["nian", 100]))
        self.assertFalse(clone.submit(1))
        self.assertIsNone(clone.update(5))

    def test_hint_progress_and_no_change_during_animation(self):
        game = CountingGame()
        for expected in (1, 2, 3):
            self.assertTrue(game.reveal_hint())
            self.assertEqual(game.hints, expected)
        self.assertFalse(game.reveal_hint())
        self.assertTrue(game.submit(1))
        self.assertFalse(game.reveal_hint())
        self.assertEqual(game.number, 85)
