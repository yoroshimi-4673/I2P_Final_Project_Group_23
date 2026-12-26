import json
import random
from tempfile import gettempdir
from uuid import uuid4
from pathlib import Path
import unittest
from unittest.mock import patch

from controllers.puzzle_controller import PuzzleController
from managers import save_manager
from managers.game_manager import GameManager
from managers.puzzle_manager import PuzzleManager


class T7CircuitTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "data" / "puzzles.json"
        self.puzzles = json.loads(path.read_text(encoding="utf-8"))
        self.game = GameManager()
        self.game.enter_space("T7")
        self.manager = PuzzleManager(self.game, self.puzzles, {})
        self.controller = PuzzleController(self.manager)

    def test_connections_for_each_rotation(self):
        for tile_type, rotations in {
            "straight": ("up down", "left right", "up down", "left right"),
            "corner": ("up right", "right down", "down left", "left up"),
            "T": ("left up right", "up right down", "right down left", "down left up"),
            "cross": ("up right down left",) * 4,
            "start": ("up", "right", "down", "left"),
            "end": ("up", "right", "down", "left"),
            "unknown": ("",) * 4,
        }.items():
            for rotation, directions in enumerate(rotations):
                with self.subTest(tile_type=tile_type, rotation=rotation):
                    expected = set(directions.split())
                    self.assertEqual(self.controller.get_circuit_connections(tile_type, rotation), expected)
                    self.assertEqual(self.controller.get_circuit_connections(tile_type, rotation + 4), expected)

    def test_adjacent_tiles_need_reciprocal_connections(self):
        start = {"type": "start", "rotation": 1}
        horizontal = {"type": "straight", "rotation": 1}
        vertical = {"type": "straight", "rotation": 0}
        connect = self.controller.are_circuit_tiles_connected
        self.assertTrue(connect(start, horizontal, "right"))
        self.assertTrue(connect(horizontal, start, "left"))
        self.assertFalse(connect(start, vertical, "right"))
        self.assertFalse(connect(start, horizontal, "left"))

    def test_generated_routes(self):
        controller = self.controller
        routes, boards = set(), set()
        for seed in range(64):
            self.game.reset_game()
            with (
                patch("controllers.puzzle_controller.random", random.Random(seed)),
                patch.object(controller, "_scramble_t7", wraps=controller._scramble_t7) as scramble,
            ):
                controller.open_puzzle("t7_circuit")
            self.assertFalse(controller.is_circuit_complete())
            self.assertEqual(len(controller.circuit_tiles), 28)
            for pos, kind, rotation in (((4, 0), "start", 1), ((0, 9), "end", 3)):
                self.assertEqual(controller.circuit_tiles[pos], dict(type=kind, rotation=rotation, rotatable=False))
            solution = scramble.call_args.args[0]
            grid = controller._circuit_grid(solution)
            initial = controller.circuit_tiles
            controller.circuit_tiles = grid
            self.assertTrue(controller.is_circuit_complete())
            route = controller.circuit_powered_tiles
            self.assertIn(len(route), (24, 26))
            turns = sum(grid[pos]["type"] == "corner" for pos in route)
            self.assertTrue(12 <= turns <= 16)
            routes.add(frozenset(route))
            boards.add(json.dumps(self.game.t7_circuit_board))
            controller.circuit_tiles = initial
            connections = controller.get_circuit_connections
            changed = sum(connections(t["type"], t["rotation"]) !=
                          connections(t["type"], initial[pos]["rotation"]) for pos, t in grid.items())
            self.assertTrue(17 <= changed <= 21)
            for pos, tile in grid.items():
                if controller.is_circuit_complete():
                    break
                for _ in range((tile["rotation"] - initial[pos]["rotation"]) % 4):
                    if controller.rotate_circuit_tile(*pos)["status"] == "correct":
                        break
            self.assertTrue(self.game.is_puzzle_solved("t7_circuit"))
            controller.close_puzzle()
        self.assertGreater(len(routes), 1)
        self.assertGreater(len(boards), 1)

    def test_board_lifetime_and_legacy_slots(self):
        c = self.controller
        c.open_puzzle("t7_circuit")
        initial = c.circuit_initial_tiles.copy()
        c.rotate_circuit_tile(4, 1)
        c.reset_circuit_state()
        self.assertEqual(c.circuit_tiles, initial)
        c.rotate_circuit_tile(4, 1)
        c.close_puzzle()
        c.open_puzzle("t7_circuit")
        self.assertEqual(c.circuit_tiles, initial)
        c.close_puzzle()
        tmp = Path(gettempdir()) / f"i2p-t7-test-{uuid4().hex}"
        tmp.mkdir()
        self.addCleanup(tmp.rmdir)
        with patch.object(save_manager, "SAVE_DIR", tmp):
            self.addCleanup(save_manager.get_save_path(1).unlink, missing_ok=True)
            save_manager.save_game(self.game, 1)
            self.game.reset_game()
            self.assertTrue(save_manager.load_game(self.game, 1))
            c.open_puzzle("t7_circuit")
            self.assertEqual(c.circuit_tiles, initial)
            c.close_puzzle()
            path = save_manager.get_save_path(1)
            old = json.loads(path.read_text(encoding="utf8"))
            old["t7_circuit_board"][0] = old["t7_circuit_board"][1]
            path.write_text(json.dumps(old), encoding="utf8")
            self.assertFalse(save_manager.load_game(self.game, 1))
            del old["t7_circuit_board"]
            path.write_text(json.dumps(old), encoding="utf8")
            self.assertTrue(save_manager.load_game(self.game, 1))
            self.assertIsNone(self.game.t7_circuit_board)
            c.open_puzzle("t7_circuit")
            self.assertIsNotNone(self.game.t7_circuit_board)
            c.close_puzzle()
            old.update(solved_puzzles=["t7_circuit"], story_events=["t7_circuit_completed"])
            path.write_text(json.dumps(old), encoding="utf8")
            self.assertTrue(save_manager.load_game(self.game, 1))
            self.assertEqual(c.open_puzzle("t7_circuit")["status"], "puzzle_solved")
            self.assertTrue(self.game.has_event("t7_circuit_completed"))
            self.assertIsNone(self.game.t7_circuit_board)

    @patch.object(PuzzleController, "_t7_path", return_value=None)
    def test_fallback_board(self, search):
        controller = self.controller
        self.assertEqual(controller.open_puzzle("t7_circuit")["status"], "input_required")
        self.assertEqual(search.call_count, 16)
        self.assertEqual(len(controller.circuit_tiles), 28)
        self.assertEqual(controller.get_circuit_tile_position("start"), (4, 0))
        self.assertEqual(controller.get_circuit_tile_position("end"), (0, 9))
        self.assertEqual(controller.circuit_tiles[(4, 0)], {"type": "start", "rotation": 1, "rotatable": False})
        self.assertEqual(controller.circuit_tiles[(0, 9)], {"type": "end", "rotation": 3, "rotatable": False})
        self.assertEqual(controller.circuit_tiles[(2, 1)], {"type": "cross", "rotation": 0, "rotatable": False})
        self.assertEqual(controller.circuit_powered_tiles, {(4, 0)})
        self.assertFalse(controller.is_circuit_complete())

    @patch.object(PuzzleController, "_t7_path", return_value=None)
    def test_rotate_reset_and_close_do_not_mutate_definition(self, search):
        controller = self.controller
        self.assertEqual(controller.rotate_circuit_tile(4, 1), {"status": "not_circuit"})
        controller.open_puzzle("t7_circuit")
        initial = {
            (tile["row"], tile["col"]): tile["rotation"]
            for tile in self.puzzles["t7_circuit"]["tiles"]
        }
        for position in ((4, 0), (0, 9), (2, 1)):
            self.assertEqual(controller.rotate_circuit_tile(*position), {"status": "fixed"})
            self.assertEqual(controller.circuit_tiles[position]["rotation"], initial[position])
        self.assertEqual(controller.rotate_circuit_tile(0, 0), {"status": "empty"})
        self.assertEqual(controller.rotate_circuit_tile(4, 1), {
            "status": "rotated", "position": (4, 1), "rotation": 1,
        })
        self.assertEqual(controller.rotate_circuit_tile(1, 1)["rotation"], 0)
        self.assertEqual(
            {position: tile["rotation"] for position, tile in controller.circuit_initial_tiles.items()},
            initial,
        )
        controller.reset_circuit_state()
        self.assertEqual({position: tile["rotation"] for position, tile in controller.circuit_tiles.items()}, initial)
        self.assertEqual(controller.circuit_powered_tiles, {(4, 0)})
        controller.rotate_circuit_tile(4, 1)
        controller.close_puzzle()
        self.assertFalse(controller.circuit_tiles)
        self.assertFalse(controller.circuit_initial_tiles)
        self.assertFalse(controller.circuit_powered_tiles)
        controller.open_puzzle("t7_circuit")
        self.assertEqual({position: tile["rotation"] for position, tile in controller.circuit_tiles.items()}, initial)

    def test_complete_only_requires_end_power_and_runs_bfs_once(self):
        controller = self.controller
        controller.open_puzzle("t7_circuit")
        controller.circuit_tiles = {
            (0, 0): {"type": "start", "rotation": 1, "rotatable": False},
            (0, 1): {"type": "straight", "rotation": 0, "rotatable": True},
            (0, 2): {"type": "end", "rotation": 3, "rotatable": False},
            (1, 1): {"type": "cross", "rotation": 0, "rotatable": False},
        }
        self.assertFalse(controller.is_circuit_complete())
        with (
            patch.object(controller, "calculate_circuit_powered_tiles",
                         wraps=controller.calculate_circuit_powered_tiles) as bfs,
            patch.object(self.manager, "apply_success", wraps=self.manager.apply_success) as apply_success,
        ):
            result = controller.rotate_circuit_tile(0, 1)
        bfs.assert_called_once_with()
        apply_success.assert_called_once_with("t7_circuit")
        self.assertEqual(controller.circuit_powered_tiles, {(0, 0), (0, 1), (0, 2)})
        self.assertEqual(result["status"], "correct")
        self.assertEqual(result["on_complete"], {"type": "story_event", "event": "t7_circuit_completed"})
        self.assertIs(controller.last_result, result)
        self.assertTrue(self.game.is_puzzle_solved("t7_circuit"))
        self.assertEqual(controller.rotate_circuit_tile(0, 1), {"status": "puzzle_solved"})
        controller.close_puzzle()
        self.assertEqual(controller.open_puzzle("t7_circuit")["status"], "puzzle_solved")
