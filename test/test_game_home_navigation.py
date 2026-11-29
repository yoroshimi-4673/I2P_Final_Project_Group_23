import ast
import unittest
from pathlib import Path


class GameHomeNavigationTests(unittest.TestCase):
    def test_space_updates_player_through_navigation_controller(self):
        source = Path(__file__).resolve().parents[1] / "game_home.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        main_loop = next(node for node in tree.body if isinstance(node, ast.While))
        space_condition = ast.dump(ast.parse("game.game_state == SPACE", mode="eval").body)
        space_branches = [
            node for node in ast.walk(main_loop)
            if isinstance(node, ast.If) and ast.dump(node.test) == space_condition
        ]
        calls = [
            node for branch in space_branches for statement in branch.body
            for node in ast.walk(statement) if isinstance(node, ast.Call)
        ]
        updates = [call for call in calls if ast.unparse(call.func) == "navigation_controller.update_player"]
        self.assertEqual(len(updates), 1)
        self.assertEqual(
            ast.unparse(updates[0]),
            "navigation_controller.update_player(dt, pressed_keys, obstacles, walkable_polygon, "
            "vp_surface, object_rects, interaction_rects)",
        )
        self.assertFalse(any(ast.unparse(call.func) == "player.update" for call in calls))
