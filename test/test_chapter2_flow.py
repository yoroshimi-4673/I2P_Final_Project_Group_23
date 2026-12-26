"""第一章結尾至第二章的流程與資料一致性回歸。"""
import ast
import copy
import json
import os
from pathlib import Path
import types
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

from controllers.hotbar_controller import HotbarController
from controllers.interaction_controller import InteractionController
from controllers.navigation_controller import NavigationController
from controllers.puzzle_controller import PuzzleController
from game_states import COUNTING, DIALOGUE, GAME_OVER, PASSWORD, SPACE
from story.chapter3_story import BAD_END, EVIDENCE
from story.chapter4_story import B_DIALOGUES, C_DIALOGUES, GOOD_END, ROUTE_A_SCENES, ROUTE_B_SCENES, ROUTE_C_SCENES
from managers.game_manager import GameManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from managers.interaction_target_manager import InteractionTargetManager
from managers.puzzle_manager import PuzzleManager
from managers.story_manager import StoryManager
from player import Player
import managers.save_manager as save_manager
from ui.game_ui import GameUI
from ui.dialogue_ui import DialogueController, draw_dialogue_box
from ui.interaction_ui import InteractionUI

ROOT = Path(__file__).resolve().parent.parent


def load_data(name):
    return json.loads((ROOT / "data" / (name + ".json")).read_text(encoding="utf-8"))


def home_function(name, namespace):
    from ui.scene_effects import illustration
    from localization import translate
    namespace.setdefault("translate", translate)
    namespace.setdefault("GAME_OVER", GAME_OVER)
    namespace.setdefault("illustration", illustration)
    from ui.terminal_readings import remember_terminal_line
    namespace.setdefault("remember_terminal_line", remember_terminal_line)
    from story.final_story import D_DOOR, D_PHOTO, D_WAKE
    from mechanisms.chapter4.zero_investigation import ZERO_SCENE
    namespace.update({key: namespace.get(key, value) for key, value in
                      dict(D_DOOR=D_DOOR, D_PHOTO=D_PHOTO, D_WAKE=D_WAKE, ZERO_SCENE=ZERO_SCENE).items()})
    from story.echo_story import ECHO_BACKGROUNDS
    namespace.setdefault("ECHO_BACKGROUNDS", ECHO_BACKGROUNDS)
    # 僅載入正式函式，避免測試啟動遊戲常駐迴圈
    namespace.setdefault("BAD_END", BAD_END)
    namespace.setdefault("EVIDENCE", EVIDENCE)
    namespace.setdefault("ROUTE_A_SCENES", ROUTE_A_SCENES)
    namespace.setdefault("ROUTE_B_SCENES", ROUTE_B_SCENES)
    namespace.setdefault("B_DIALOGUES", B_DIALOGUES)
    namespace.setdefault("C_DIALOGUES", C_DIALOGUES)
    namespace.setdefault("ROUTE_C_SCENES", ROUTE_C_SCENES)
    namespace.setdefault("GOOD_END", GOOD_END)
    namespace.setdefault("COUNTING", COUNTING)
    tree = ast.parse((ROOT / "game_home.py").read_text(encoding="utf-8"))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), "<game_home>", "exec"), namespace)
    return namespace[name]


def prepare_developer_fixture(controller, preset_id):
    """建立個別回歸場景，不依賴公開跳關清單。"""
    controller.game.reset_game()
    controller.story.reset_story_state()
    controller.game.chapter3_trial = True
    getattr(controller, "_" + preset_id)()


def record_t7_prerequisites(game):
    game.solve_puzzle("t7_desk_drawer")
    game.discover_item("future_fragment")
    for event in ("t7_fragment_confirmed", "t7_rubbing_completed", "t7_letter_read"):
        game.complete_event(event)
    for knowledge in ("number_0347", "future_age_14"):
        game.learn_knowledge(knowledge)


class Chapter2FlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.objects = load_data("objects")
        self.puzzles = load_data("puzzles")
        self.dialogues = load_data("dialogue")
        self.layout = load_data("ui_layout")
        self.build(GameManager())

    def build(self, game):
        self.game = game
        self.dialogue = DialogueController()
        self.dialogue.start = Mock(wraps=self.dialogue.start)
        self.story = StoryManager(game, self.dialogue, Mock(), self.dialogues)
        self.manager = PuzzleManager(game, self.puzzles, self.objects)
        self.puzzle = PuzzleController(self.manager)
        self.puzzle._scramble_t7 = Mock(wraps=self.puzzle._scramble_t7)
        self.game_ui = GameUI(self.layout, load_data("levels"), self.objects)
        self.ui = InteractionUI(self.game_ui, game, self.objects, self.game_ui.levels, self.puzzle)
        self.interaction = InteractionController(self.ui, self.story, game, self.puzzle)
        self.finish = home_function("finish_dialogue_and_open_ready_puzzle", {
            "game": game, "story_manager": self.story,
            "interaction_controller": self.interaction, "SPACE": SPACE,
            "gm_trial_mode": False, "screen": self.screen, "save_controller": Mock(),
        })
        self.advance = home_function("advance_current_dialogue", {
            "game": game,
            "dialogue_controller": self.dialogue,
            "interaction_controller": self.interaction,
            "finish_dialogue_and_open_ready_puzzle": self.finish,
        })

    def open(self, object_id):
        # pending Rect 不在此測試猜測，直接呼叫 E 所用入口
        self.interaction.open_object(object_id)

    def test_corridor_no_arrows_after_unlock(self):
        self.game.enter_space("CH2_CORRIDOR")
        for event in ("t0_unlocked", "t7_unlocked", "t3_unlocked", "scene_13_started", "space_d_unlocked"):
            self.game.complete_event(event)
            with patch.object(self.game_ui, "draw_asset", wraps=self.game_ui.draw_asset) as draw:
                self.game_ui.draw_space(self.screen, self.game, (-1, -1))
                self.assertNotIn("guide_arrow.png", str(draw.call_args_list))

    def test_corridor_preserves_door_without_arrows_on_load(self):
        self.game.enter_space("CH2_CORRIDOR")
        self.game.complete_event("t0_unlocked")
        self.game.complete_event("scene_10_entered_once")
        restored = GameManager()
        # 用記憶體中的存檔驗證事件復原
        with patch.object(save_manager, "_write_slot") as write:
            save_manager.save_game(self.game, 2)
        saved_data = json.loads(json.dumps(write.call_args.args[1]))
        with patch.object(save_manager, "_read_slot", return_value=saved_data):
            self.assertTrue(save_manager.load_game(restored, 2))

        self.assertEqual(restored.current_space, "CH2_CORRIDOR")
        self.assertTrue(restored.has_event("t0_unlocked"))
        self.assertNotIn("guide_arrows", self.layout["spaces"]["CH2_CORRIDOR"])

    def click(self, control):
        buttons = self.ui.draw(self.screen, (0, 0))
        self.assertIn(control, buttons)
        self.interaction.handle_click(buttons, buttons[control].center)

    def expect_dialogue(self, name):
        self.assertEqual(self.game.game_state, SPACE if name == "scene_09_entry" else DIALOGUE)
        self.assertEqual(self.dialogue.start.call_args.args[0], name)

    def read_current_dialogue(self):
        lines = self.dialogue.lines
        while not self.dialogue.finished and self.dialogue.lines is lines:
            self.advance()  # 走正式的各頁各句完成流程

    def click_circuit_tile(self, position):
        buttons = self.ui.draw(self.screen, (0, 0))
        self.interaction.handle_click(buttons, buttons["_tiles"][position].center)

    def solve_circuit(self):
        solution = self.puzzle._scramble_t7.call_args.args[0]
        for tile in solution:
            position = tile["row"], tile["col"]
            current = self.puzzle.circuit_tiles[position]["rotation"]
            for _ in range((tile["rotation"] - current) % 4):
                self.click_circuit_tile(position)
                if self.puzzle.current_puzzle_id is None:
                    return

    def test_t7_circuit_draw_reset_exit_and_reentry(self):
        self.game.complete_event("t7_unlocked")
        self.assertTrue(self.story.enter_t7())
        self.expect_dialogue("scene_11_circuit_intro")
        self.finish()
        self.assertEqual((self.puzzle.current_puzzle_id, self.ui.mode), ("t7_circuit", "circuit"))
        buttons = self.ui.draw(self.screen, (0, 0))
        self.assertEqual(len(buttons["_tiles"]), 28)
        self.assertEqual(buttons["_tiles"][(4, 0)], pygame.Rect(75, 339, 66, 66))
        self.assertEqual(buttons["_tiles"][(0, 8)].right, buttons["_tiles"][(0, 9)].left)
        self.assertEqual(set(self.interaction.get_interaction_rect_buttons(buttons)), {"reset", "leave"})
        tile = (4, 1)
        initial = self.puzzle.circuit_tiles[tile]["rotation"]
        self.click_circuit_tile(tile)
        self.assertEqual(self.puzzle.circuit_tiles[tile]["rotation"], (initial + 1) % 4)
        self.click("reset")
        self.assertEqual(self.puzzle.circuit_tiles[tile]["rotation"], initial)
        self.click_circuit_tile(tile)
        self.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
        self.assertEqual(self.puzzle.circuit_tiles[tile]["rotation"], initial)
        self.click_circuit_tile(tile)
        escape = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        self.interaction.handle_key(escape)
        self.assertEqual(self.ui.mode, "circuit_exit_confirmation")
        self.assertEqual(set(self.ui.draw(self.screen, (0, 0))), {"continue", "leave"})
        self.interaction.handle_key(escape)
        self.assertEqual(self.ui.mode, "circuit")
        self.assertEqual(self.puzzle.circuit_tiles[tile]["rotation"], (initial + 1) % 4)
        self.click("leave")
        self.click("continue")
        self.assertEqual(self.ui.mode, "circuit")
        self.click("leave")
        self.click("leave")
        self.assertEqual(self.game.current_space, "CH2_CORRIDOR")
        self.assertEqual(self.interaction.pending_entry_object, "door_t7")
        self.assertFalse(self.puzzle.circuit_tiles)
        self.assertIsNone(self.puzzle.current_puzzle_id)
        self.story.enter_t7()
        self.expect_dialogue("scene_11_circuit_intro")
        self.finish()
        self.assertEqual(self.puzzle.circuit_tiles[tile]["rotation"], initial)

    def test_t7_circuit_completion_lights_room_and_survives_save_load(self):
        self.game.complete_event("t7_unlocked")
        self.story.enter_t7()
        overlay = home_function("draw_t7_power_outage_overlay", {
            "game": self.game, "pygame": pygame, "story_manager": self.story,
        })
        surface = pygame.Surface((2, 2))
        surface.fill("white")
        overlay(surface)
        self.assertEqual(surface.get_at((0, 0))[:3], (51, 51, 51))
        self.finish()
        self.solve_circuit()
        self.assertFalse(self.game.has_event("t7_circuit_completed"))
        self.assertFalse(self.ui.is_open())
        self.assertIsNone(self.puzzle.current_puzzle_id)
        surface.fill("white")
        overlay(surface)
        self.assertEqual(surface.get_at((0, 0))[:3], (255, 255, 255))
        self.advance_puzzle_success("t7_circuit")
        self.assertTrue(self.game.has_event("t7_circuit_completed"))
        self.assertTrue(self.game.is_puzzle_solved("t7_circuit"))
        self.assertFalse(self.ui.is_open())
        self.expect_dialogue("scene_11_entry")
        surface.fill("white")
        overlay(surface)
        self.assertEqual(surface.get_at((0, 0))[:3], (255, 255, 255))
        self.finish()

        with patch.object(save_manager, "_write_slot") as write:
            save_manager.save_game(self.game, 1)
            saved = json.loads(json.dumps(write.call_args.args[1]))
        restored = GameManager()
        with patch.object(save_manager, "_read_slot", return_value=saved):
            self.assertTrue(save_manager.load_game(restored, 1))
        self.build(restored)
        self.assertTrue(restored.has_event("t7_circuit_completed"))
        self.assertTrue(restored.is_puzzle_solved("t7_circuit"))
        self.assertTrue(self.story.enter_t7())
        self.assertEqual(restored.game_state, SPACE)
        self.dialogue.start.assert_not_called()
        self.assertFalse(self.ui.is_open())

    def password(self, object_id, answer):
        self.open(object_id)
        if self.ui.mode == "dial_password":
            self.set_dial_password(answer)
            self.click("confirm")
        else:
            for digit in answer:
                self.click(digit)

    def set_dial_password(self, answer):
        for index, target in enumerate(map(int, answer)):
            steps = (target - self.puzzle.dial_digits[index]) % 10
            step = 1 if steps <= 5 else -1
            for _ in range(min(steps, 10 - steps)):
                self.click_dial(index, step)

    def click_dial(self, index, step, screen=None):
        screen = self.screen if screen is None else screen
        buttons = self.ui.dial_password_controls(screen)
        self.interaction.handle_click(buttons, buttons["_dial_regions"][index, step].center)

    def test_dial_password_wraps_and_preserves_input_until_game_reset(self):
        drawer = "t0_bedside_drawer"
        safe = "t0_child_safe"
        escape = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        self.game.enter_space("T0")
        self.game.solve_puzzle("t0_diary_restore")
        self.open(drawer)
        self.assertEqual(self.puzzle.dial_digits, [0, 0, 0])
        self.click_dial(0, 1)
        self.assertEqual(self.puzzle.dial_digits, [1, 0, 0])
        self.click_dial(1, -1)
        self.assertEqual(self.puzzle.dial_digits, [1, 9, 0])
        self.click_dial(1, 1)
        self.assertEqual(self.puzzle.dial_digits, [1, 0, 0])
        self.set_dial_password("120")
        self.click("confirm")
        self.assertEqual(self.ui.result["message"], "抽屜卡住了。")
        self.assertEqual(self.puzzle.dial_digits, [1, 2, 0])
        self.interaction.handle_key(escape)
        self.assertFalse(self.ui.is_open())
        self.open(safe)
        self.assertEqual(self.puzzle.dial_digits, [0, 0])
        self.click_dial(1, -1)
        self.click("back")
        self.open(drawer)
        self.assertEqual(self.puzzle.dial_digits, [1, 2, 0])
        self.interaction.handle_key(escape)
        self.open(safe)
        self.assertEqual(self.puzzle.dial_digits, [0, 9])
        self.interaction.handle_key(escape)
        self.game.reset_game()
        self.game.enter_space("T0")
        self.game.solve_puzzle("t0_diary_restore")
        self.open(drawer)
        self.assertEqual(self.puzzle.dial_digits, [0, 0, 0])
        self.ui.close()
        self.open(safe)
        self.assertEqual(self.puzzle.dial_digits, [0, 0])

    def test_dial_password_ignores_keyboard_and_reopens_solved_message(self):
        puzzle_id = "t0_bedside_drawer"
        self.game.enter_space("T0")
        self.open(puzzle_id)
        self.set_dial_password("121")
        controls = self.ui.draw(self.screen, (0, 0))
        self.assertEqual(set(controls), {"_dial_regions", "confirm", "back"})
        self.interaction.last_buttons = controls
        self.interaction.update_interaction_hover_focus(controls, controls["confirm"].center)
        keys = [
            *range(pygame.K_0, pygame.K_9 + 1), pygame.K_BACKSPACE, pygame.K_RETURN,
            pygame.K_KP_ENTER, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB,
        ]
        for key in keys:
            self.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.assertEqual(self.puzzle.dial_digits, [1, 2, 1])
        self.assertFalse(self.game.is_puzzle_solved(puzzle_id))
        self.click("confirm")
        self.advance_puzzle_success(puzzle_id)
        self.assertTrue(self.game.is_puzzle_solved(puzzle_id))
        self.acknowledge_rewards("pencil", "t0_diary_page_4")
        self.open(puzzle_id)
        self.assertEqual(self.ui.mode, "message")
        self.assertEqual(self.ui.result["status"], "puzzle_solved")

    def test_dial_back_matches_escape_without_submitting_or_spending_attempts(self):
        puzzle_id = "t3_time_capsule"
        self.game.enter_space("T3")
        self.game.complete_event("t3_time_capsule_found")
        self.game.learn_knowledge("number_0347")
        self.open(puzzle_id)
        self.click("confirm")  # 先用掉一次，驗證返回也不會把剩餘次數重設。
        self.assertEqual(self.puzzle.remaining_attempts, 2)
        self.set_dial_password("0347")
        escape = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)

        with patch.object(self.puzzle, "submit", wraps=self.puzzle.submit) as submit:
            for exit_action in (lambda: self.click("back"), lambda: self.interaction.handle_key(escape)):
                self.interaction.last_buttons = self.ui.draw(self.screen, (0, 0))
                exit_action()
                submit.assert_not_called()
                self.assertFalse(self.ui.is_open())
                self.assertIsNone(self.puzzle.current_puzzle_id)
                self.assertEqual(self.interaction.last_buttons, {})
                self.assertEqual(self.game.game_state, SPACE)
                self.assertEqual(self.manager.get_remaining_attempts(puzzle_id), 2)
                self.assertFalse(self.game.is_puzzle_solved(puzzle_id))
                self.open(puzzle_id)
                self.assertEqual(self.puzzle.dial_digits, [0, 3, 4, 7])

    def test_dial_password_is_transient_across_save_and_restart(self):
        self.game.enter_space("T0")
        self.open("t0_bedside_drawer")
        self.set_dial_password("120")
        self.ui.close()
        with patch.object(save_manager, "_write_slot") as write:
            save_manager.save_game(self.game, 1)
            saved = json.loads(json.dumps(write.call_args.args[1]))
        self.open("t0_bedside_drawer")
        self.assertEqual(self.puzzle.dial_digits, [1, 2, 0])
        restored = GameManager()
        with patch.object(save_manager, "_read_slot", return_value=saved):
            self.assertTrue(save_manager.load_game(restored, 1))
        self.build(restored)
        self.open("t0_bedside_drawer")
        self.assertEqual(self.puzzle.dial_digits, [0, 0, 0])

    def test_dial_highlight_and_hit_regions_follow_scaled_art(self):
        self.game.solve_puzzle("t0_diary_restore")
        self.game.complete_event("t3_time_capsule_found")
        self.game.learn_knowledge("number_0347")
        for room, puzzle_id in (
            ("T0", "t0_bedside_drawer"), ("T0", "t0_child_safe"),
            ("T7", "t7_desk_drawer"), ("T3", "t3_time_capsule"),
        ):
            self.game.enter_space(room)
            self.open(puzzle_id)
            layout = self.layout["chapter2_password_locks"][puzzle_id]
            for size in ((800, 600), (1000, 750), (640, 480)):
                with self.subTest(puzzle=puzzle_id, size=size):
                    screen = pygame.Surface(size)
                    screen.fill((0, 0, 0))
                    buttons = self.ui.draw(screen, (0, 0))
                    regions = buttons["_dial_regions"]
                    self.assertEqual(len(regions), 2 * len(self.puzzle.dial_digits))
                    for index, slot in enumerate(layout["digit_slots"]):
                        up, down = regions[index, 1], regions[index, -1]
                        self.assertEqual(up.bottom, down.top)
                        self.assertEqual(up.union(down), self.game_ui.scale_rect(screen, slot))
                    up, down = regions[0, 1], regions[0, -1]
                    before = screen.get_at(up.center), screen.get_at(down.center)
                    screen.fill((0, 0, 0))
                    self.ui.draw(screen, up.center)
                    self.assertNotEqual(screen.get_at(up.center), before[0])
                    self.assertEqual(screen.get_at(down.center), before[1])
                    screen.fill((0, 0, 0))
                    self.ui.draw(screen, down.center)
                    self.assertEqual(screen.get_at(up.center), before[0])
                    self.assertNotEqual(screen.get_at(down.center), before[1])
                    digit = self.puzzle.dial_digits[0]
                    self.click_dial(0, 1, screen)
                    self.assertEqual(self.puzzle.dial_digits[0], (digit + 1) % 10)
                    self.click_dial(0, -1, screen)
                    self.assertEqual(self.puzzle.dial_digits[0], digit)

                    back_rect = self.game_ui.scale_rect(screen, layout["back_button"])
                    confirm_rect = self.game_ui.scale_rect(screen, layout["confirm_button"])
                    with patch.object(self.game_ui, "draw_button", wraps=self.game_ui.draw_button) as draw:
                        controls = self.ui.draw(screen, back_rect.center)
                    draw.assert_any_call(screen, "返回", back_rect, True)
                    draw.assert_any_call(screen, "確認", confirm_rect, False)
                    self.assertEqual(controls["confirm"], confirm_rect)
                    self.assertEqual(controls["back"], back_rect)
                    self.assertEqual(controls, self.ui.dial_password_controls(screen))
                    self.interaction.handle_click(controls, back_rect.center)
                    self.assertFalse(self.ui.is_open())
                    self.open(puzzle_id)
            self.ui.close()

    def acknowledge_success(self, message):
        self.assertEqual(self.ui.mode, "message")
        self.assertEqual(self.ui.result["message"], message)
        self.click("ok")

    def advance_puzzle_success(self, puzzle_id):
        self.expect_dialogue(puzzle_id)
        config = self.puzzles[puzzle_id]
        self.assertEqual(self.dialogue.get_current_line()["text"], config["success_message"])
        self.assertIsNone(self.puzzle.current_puzzle_id)
        self.assertFalse(self.ui.is_open())
        rewards = [reward["value"] for reward in config.get("rewards", [])]
        for item in rewards:
            self.assertFalse(self.game.has_item(item))
        self.advance()
        self.dialogue.update(10)
        self.assertEqual(self.game.game_state, DIALOGUE)
        self.assertEqual(self.story.pending_puzzle_id, puzzle_id)
        for item in rewards:
            self.assertFalse(self.game.has_item(item))
        self.advance()
        for item in rewards:
            self.assertTrue(self.game.has_item(item))

    def acknowledge_rewards(self, *items):
        for item in items:
            self.assertEqual(self.ui.mode, "item_notification")
            self.assertEqual(self.ui.notification["item_id"], item)
            self.click("ok")
        self.assertFalse(self.ui.is_open())

    def test_t7_letter_notification_keyboard_opens_reader(self):
        for key in (pygame.K_RETURN, pygame.K_ESCAPE):
            with self.subTest(key=key):
                self.game.reset_game()
                self.game.enter_space("T7")
                self.open("t7_desk")
                self.click("t7_letter")
                self.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=key))
                self.assertEqual(self.ui.mode, "readable")
                self.assertFalse(self.game.has_event("t7_letter_read"))
                self.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
                self.assertTrue(self.game.t7_letter_is_read())
                self.expect_dialogue("scene_11_letter")

    def test_letter_reader_falls_back_to_thumbnail_and_discovered_letter_stays_hidden(self):
        self.game.enter_space("T7")
        letter = self.objects["t7_letter"]
        letter.pop("reader_asset")
        self.ui.open_readable("t7_letter")
        self.assertEqual(self.ui.result["asset"], letter["ui_asset"])
        self.ui.close()

        self.game.add_item("t7_letter")
        self.game.remove_item("t7_letter")
        self.open("t7_desk")
        self.assertEqual(
            [child["object_id"] for child in self.ui.result["contents"]],
            ["t7_desk_drawer"]
        )
        self.interaction.open_container_child("t7_letter")
        self.assertEqual(self.ui.mode, "container")
        self.assertFalse(self.game.has_item("t7_letter"))

    def enter_chapter2_from_chapter1_exit(self):
        self.assertEqual(self.game.current_space, "C")
        if not self.game.is_puzzle_solved("chapter1_password"):
            self.password("exit_door", self.puzzles["chapter1_password"]["answer"])
            self.advance_puzzle_success("chapter1_password")
            self.click("ok")
            self.click("back")
            self.expect_dialogue("photo_back_story")
            self.finish()
        self.open("exit_door")
        self.assertEqual(self.ui.mode, "door")
        self.click("enter")
        self.expect_dialogue("chapter_1_end")
        self.assertEqual(self.story.dialogue_after_action, "start_chapter2")
        self.assertFalse(self.ui.is_open())
        self.finish()
        self.assertEqual(self.game.chapter, 2)
        self.assertEqual(self.game.current_scene, "scene_09_corridor")
        self.assertEqual(self.game.current_space, "CH2_CORRIDOR")
        self.expect_dialogue("scene_09_entry")
        self.assertTrue(self.game.has_event("t0_unlocked"))

    def test_chapter_transition_preserves_existing_progress(self):
        self.game.add_item("photo_1")
        self.game.add_item("fragment_1")
        self.game.solve_puzzle("chapter1_password")
        self.game.complete_event("chapter1_password_solved")
        self.game.learn_knowledge("existing_knowledge")
        self.game.play_time = 321
        inventory = list(self.game.inventory)
        puzzles = list(self.game.solved_puzzles)
        knowledge = list(self.game.knowledge)
        session_start = self.game.session_start
        self.game.enter_space("C")
        self.enter_chapter2_from_chapter1_exit()
        self.assertEqual(self.game.inventory, ["photo_1"])
        self.assertEqual(self.game.discovered_items, inventory)
        self.assertEqual(self.game.solved_puzzles, puzzles)
        self.assertEqual(self.game.knowledge, knowledge)
        self.assertFalse(self.game.has_event("photo_back_seen"))
        self.assertTrue(self.game.has_event("chapter1_password_solved"))
        self.assertEqual(self.game.play_time, 321)
        self.assertEqual(self.game.session_start, session_start)
        self.finish()
        self.assertEqual(self.game.game_state, SPACE)
        self.assertEqual(self.game.current_scene, "scene_09_corridor")
        self.assertEqual(self.game.current_space, "CH2_CORRIDOR")
        self.assertEqual(self.story.chapter_end_text,
                         "你只解開了一把鎖。但你還沒解開自己。")

    def test_forced_anchor_puzzle_opens_after_fragment_dialogue(self):
        self.game.enter_space("T0")
        self.game.solve_puzzle("t0_diary_restore")
        for item in ("past_fragment", "future_fragment"):
            self.game.add_item(item)
        self.password("t0_child_safe", "21")
        self.advance_puzzle_success("t0_child_safe")
        self.assertFalse(self.game.has_event("t0_completed"))
        self.acknowledge_rewards("present_fragment")
        self.expect_dialogue("scene_10_fragment")
        self.game.current_space = "CH2_CORRIDOR"
        self.game.current_scene = "scene_13_anchor_terminal"
        self.game.complete_event("scene_13_started")
        self.game.scene13_anchor_slots.update({slot: slot + "_fragment" for slot in ("past", "present", "future")})
        self.game.complete_event("anchor_age_puzzle_ready")
        self.finish()
        self.assertEqual(self.ui.mode, "multi_input")
        self.assertEqual(self.puzzle.current_puzzle_id, "anchor_age_verification")

    def test_chapter1_end_to_scene13(self):
        g = self.game
        for name in ("current_scene", "current_space", "inventory", "knowledge",
                     "story_events", "solved_puzzles", "puzzle_attempts"):
            self.assertTrue(hasattr(g, name))
        self.game.enter_space("C")
        self.enter_chapter2_from_chapter1_exit()
        self.play_chapter2_to_anchor()

    def play_chapter2_to_t7(self):
        g = self.game
        self.expect_dialogue("scene_09_entry")
        self.assertTrue(g.has_event("t0_unlocked"))
        self.assertFalse(g.has_event("t7_unlocked"))
        self.assertFalse(g.has_event("t3_unlocked"))
        self.finish()
        self.open("ch2_terminal")
        self.expect_dialogue("scene_09_terminal")
        self.read_current_dialogue()
        self.click("close")
        for door, label in (("door_t7", "T+7"), ("door_t3", "T-3")):
            self.open(door)
            self.assertEqual(self.dialogue.start.call_args.args[1][0]["text"], label)
            self.assertEqual(len(self.dialogue.start.call_args.args[1]), 2)
            self.finish()
            self.assertEqual(g.current_space, "CH2_CORRIDOR")
        self.open("door_t0")
        self.assertEqual(g.current_space, "CH2_CORRIDOR")
        self.finish()
        self.expect_dialogue("scene_10_entry")
        self.finish()
        self.open("t0_height_marks")
        self.assertEqual(self.ui.mode, "inspectable")
        self.click("back")
        self.password("t0_bedside_drawer", "121")
        self.advance_puzzle_success("t0_bedside_drawer")
        self.assertTrue(g.has_item("pencil"))
        self.assertTrue(g.has_item("t0_diary_page_4"))
        self.acknowledge_rewards("pencil", "t0_diary_page_4")
        self.open("t0_bed")
        self.click("t0_pillow")
        self.click("yes")
        self.assertEqual((self.ui.mode, self.ui.notification["item_id"]), ("item_notification", "t0_diary_page_2"))
        with patch.object(self.ui, "draw_multiline_text", wraps=self.ui.draw_multiline_text) as draw_text:
            self.click("ok")
            draw_text.assert_called_once()
            self.assertEqual(draw_text.call_args.args[1], self.objects["t0_diary_page_2"]["description"])
        self.assertEqual(self.ui.mode, "container")
        self.ui.close()
        self.assertTrue(g.has_item("t0_diary_page_2"))
        g = self.game
        self.open("t0_windowsill")
        self.assertEqual(self.ui.mode, "searchable")
        self.click("yes")
        self.acknowledge_rewards("t0_diary_page_5")
        self.assertTrue(g.has_item("t0_diary_page_5"))
        self.open("t0_desk")
        self.click("t0_diary")
        for index, page in enumerate((2, 4, 5)):
            if index:
                self.click("diary_next_page")
            buttons = self.ui.draw(self.screen, (0, 0))
            item = f"t0_diary_page_{page}"
            rect = buttons["_drag_rects"][item]
            self.interaction.start_diary_drag(item, rect, rect.center)
            target = buttons[f"diary_slot:page_{page}"].center
            self.interaction.update_diary_drag(target)
            self.interaction.finish_diary_drag(buttons, target)
        self.click("confirm")
        self.assertTrue(g.is_puzzle_solved("t0_diary_restore"))
        self.acknowledge_success("日記頁已經按照月份恢復。")
        self.acknowledge_rewards("t0_fixed_diary")
        self.password("t0_child_safe", "21")
        self.advance_puzzle_success("t0_child_safe")
        self.assertTrue(g.has_item("present_fragment"))
        self.assertFalse(g.has_item("rubbing_paper"))
        self.assertFalse(g.has_event("t0_completed"))
        self.acknowledge_rewards("present_fragment")
        self.expect_dialogue("scene_10_fragment")
        self.finish()
        self.assertEqual(g.current_space, "T0")
        self.assertTrue(g.has_event("t0_completed"))
        self.open("t0_exit_door")
        self.click("leave")
        self.open("door_t7")
        self.finish()
        self.expect_dialogue("scene_11_circuit_intro")
        self.finish()
        self.solve_circuit()
        self.advance_puzzle_success("t7_circuit")
        self.expect_dialogue("scene_11_entry")
        self.finish()

    def play_chapter2_to_anchor(self):
        self.play_chapter2_to_t7()
        g = self.game
        self.open("t7_desk")
        self.assertEqual(
            [child["object_id"] for child in self.ui.result["contents"]],
            ["t7_letter", "t7_desk_drawer"]
        )
        self.click("t7_letter")
        self.assertEqual(self.ui.notification["item_id"], "t7_letter")
        self.assertTrue(g.has_discovered_item("t7_letter"))
        self.assertFalse(g.has_event("t7_letter_read"))
        self.assertFalse(g.has_knowledge("future_age_14"))
        self.click("ok")
        self.assertEqual(self.ui.mode, "readable")
        self.assertFalse(g.has_event("t7_letter_read"))
        self.assertEqual(self.ui.result["asset"], self.objects["t7_letter"]["reader_asset"])
        self.click("close")
        self.expect_dialogue("scene_11_letter")
        self.assertTrue(g.has_event("t7_letter_read"))
        self.finish()
        hotbar = HotbarController(g, self.game_ui, self.ui, self.interaction)
        g = self.game
        self.assertTrue(g.has_knowledge("future_age_14"))
        letter_dialogue_count = self.dialogue.start.call_count
        hotbar.open_item("t7_letter")
        self.assertEqual(self.ui.mode, "readable")
        self.click("close")
        self.assertEqual(self.dialogue.start.call_count, letter_dialogue_count)
        self.open("t7_desk")
        self.click("t7_desk_drawer")
        self.assertEqual(self.puzzle.current_puzzle_id, "t7_desk_drawer")
        self.set_dial_password("307")
        self.click("confirm")
        self.advance_puzzle_success("t7_desk_drawer")
        self.assertFalse(g.has_event("t7_completed"))
        self.acknowledge_rewards("rubbing_paper")
        self.assertFalse(g.has_item("future_fragment"))
        for missing in ("pencil", "rubbing_paper"):
            g.remove_item(missing)
            self.open("t7_broken_bed")
            self.assertEqual(self.ui.mode, "message")
            self.assertFalse(g.has_knowledge("number_0347"))
            g.add_item(missing)
        self.open("t7_broken_bed")
        self.expect_dialogue("scene_11_rubbing")
        for _ in range(3):
            self.dialogue.complete_current_line()
            self.advance()
        self.assertEqual(self.ui.notification["item_id"], "rubbing_paper_after_codex")
        self.click("ok")
        self.read_current_dialogue()
        self.assertTrue(g.has_knowledge("number_0347"))
        self.expect_dialogue("scene_11_fragment")
        self.read_current_dialogue()
        self.assertEqual(g.current_space, "T7")
        self.open("t7_exit_door")
        self.click("leave")
        g.add_item("t7_letter")
        self.open("door_t3")
        self.finish()
        self.expect_dialogue("scene_12_warning")
        self.assertEqual(g.current_space, "CH2_CORRIDOR")
        self.finish()
        self.expect_dialogue("scene_12_entry")
        self.assertEqual(g.current_space, "T3")
        for item in ("pencil", "rubbing_paper", "t7_letter"):
            self.assertFalse(g.has_item(item))
        self.assertTrue(g.has_knowledge("number_0347"))
        self.assertTrue(g.has_item("present_fragment"))
        self.assertFalse(g.has_item("future_fragment"))
        self.finish()

        self.play_t3_to_anchor()

    def grow_flower(self):
        def operate(key):
            self.open(key)
            self.click("operate")

        def travel(destination):
            self.open(self.game.current_space.lower() + "_exit_door")
            self.click("leave")
            self.assertFalse(self.game.has_event("scene_13_started"))
            self.open("door_" + destination.lower())
            self.read_current_dialogue()
            self.assertEqual(self.game.current_space, destination)

        operate("watering_can")
        self.acknowledge_rewards("watering_can")
        self.assertTrue(self.game.chapter2_time.curtains["T3"])
        operate("t3_pot")
        self.assertFalse(self.game.has_item("seed_bag"))
        operate("t3_pot")
        travel("T0")
        operate("t0_pot")
        operate("t0_curtain")
        self.assertFalse(self.game.chapter2_time.curtains["T7"])
        travel("T7")
        operate("t7_curtain")
        self.assertTrue(self.game.flower_reward_ready())
        operate("t7_pot")
        self.acknowledge_rewards("future_fragment")
        self.assertFalse(self.game.flower_reward_ready())

    def play_t3_to_anchor(self):
        g = self.game
        for object_id in ("t3_bed", "t3_wardrobe"):
            self.open(object_id)
            self.assertEqual(self.ui.mode, "container" if object_id == "t3_bed" else "inspectable")
            self.click("close" if object_id == "t3_bed" else "back")
            self.assertTrue(g.has_event(object_id + "_searched"))
            self.assertTrue(g.has_event("scene_12_wrong_search_seen"))
            if object_id == "t3_bed":
                self.expect_dialogue("scene_12_wrong_search")
                self.finish()
            else:
                self.assertEqual(g.game_state, SPACE)
                self.assertFalse(self.ui.is_open())
        self.open("t3_time_capsule")
        self.assertEqual(self.ui.mode, "message")
        self.assertIsNone(self.puzzle.current_puzzle_id)
        self.open("t3_windowsill")
        self.assertTrue(g.has_event("t3_time_capsule_found"))
        self.password("t3_time_capsule", "0347")
        self.assertEqual(self.manager.get_remaining_attempts("t3_time_capsule"), 3)
        self.puzzle.turn_password_dial(0, 1)
        self.assertEqual(self.puzzle.password_dial_states["t3_time_capsule"], [0, 3, 4, 7])
        self.assertEqual(self.puzzle.submit()["status"], "no_puzzle")
        self.advance_puzzle_success("t3_time_capsule")
        self.assertEqual(self.manager.get_remaining_attempts("t3_time_capsule"), 3)
        self.assertTrue(g.has_item("past_fragment"))
        self.assertTrue(g.has_item("t3_note"))
        self.assertFalse(g.has_event("t3_capsule_opened"))
        self.acknowledge_rewards("past_fragment", "t3_note", "seed_bag")
        self.expect_dialogue("scene_12_note")
        self.finish()
        self.open("t3_bed_board")
        self.assertEqual(self.ui.mode, "message")
        self.click("ok")
        self.open("t3_desk")
        self.click("t3_knife")
        self.assertEqual((self.ui.mode, self.ui.notification["item_id"]), ("item_notification", "t3_knife"))
        self.assertTrue(g.has_item("t3_knife"))
        self.click("ok")
        self.click("close")
        self.assertEqual(g.game_state, SPACE)
        g = self.game
        self.open("t3_bed")
        self.click("t3_bed_board")
        self.expect_dialogue("scene_12_carving")
        self.finish()
        self.assertEqual(g.game_state, SPACE)
        self.assertTrue(g.has_event("t3_completed"))
        if not g.t7_fragment_was_acquired():
            self.grow_flower()
        self.open(g.current_space.lower() + "_exit_door")
        self.click("leave")
        self.assertEqual(g.current_scene, "scene_13_anchor_terminal")
        g = self.game
        self.expect_dialogue("scene_13_entry")
        self.finish()
        self.open("ch2_terminal")
        buttons = self.ui.draw(self.screen, (0, 0))
        self.interaction.start_anchor_drag(buttons, buttons["fragment:past_fragment"].center)
        attempts = copy.deepcopy(g.puzzle_attempts)
        self.interaction.finish_anchor_drag(buttons, buttons["slot:present"].center)
        self.assertEqual(self.ui.result["status"], "wrong_slot")
        self.assertEqual(g.puzzle_attempts, attempts)
        self.assertEqual(self.ui.mode, "anchor_fragments")
        for item, slot in (("past_fragment", "past"), ("present_fragment", "present"),
                           ("future_fragment", "future")):
            buttons = self.ui.draw(self.screen, (0, 0))
            self.interaction.start_anchor_drag(buttons, buttons["fragment:" + item].center)
            self.interaction.finish_anchor_drag(buttons, buttons["slot:" + slot].center)
        self.expect_dialogue("scene_13_terminal")
        self.finish()
        self.assertEqual(self.ui.mode, "multi_input")
        self.click("back")
        self.open("ch2_terminal")
        self.assertEqual(self.ui.mode, "multi_input")
        self.assertEqual(self.puzzle.multi_input, {"past": "", "present": "", "future": ""})
        for field, value in (("past", "4"), ("present", "7"), ("future", "14")):
            self.click("field:" + field)
            for digit in value:
                self.click(digit)
        self.click("submit")
        self.expect_dialogue("scene_13_success")
        self.finish()
        self.assertTrue(g.has_event("anchor_verified"))
        self.assertTrue(g.has_event("space_d_unlocked"))
        self.assertEqual(g.current_space, "CH2_CORRIDOR")
        self.assertEqual(g.current_scene, "scene_13_anchor_terminal")
        self.assertEqual(g.game_state, SPACE)
        self.assertFalse(self.ui.is_open())
        manager = MapManager(self.layout, self.game_ui, g)
        self.assertIn("door_d", manager.get_interaction_rects("CH2_CORRIDOR", self.screen))

    def test_capsule_and_age_failure_paths(self):
        self.game.enter_space("T3")
        self.game.complete_event("t3_time_capsule_found")
        self.open("t3_time_capsule")
        self.assertEqual(self.ui.result["status"], "puzzle_unavailable")
        self.game.learn_knowledge("number_0347")
        self.open("t3_time_capsule")
        self.assertEqual(self.puzzle.dial_digits, [0, 0, 0, 0])
        self.click_dial(0, 1)
        self.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.open("t3_time_capsule")
        self.assertEqual(self.puzzle.dial_digits, [1, 0, 0, 0])
        self.assertEqual(self.puzzle.remaining_attempts, 3)
        for answer, remaining in (("1111", 2), ("2222", 1), ("3333", 0)):
            self.set_dial_password(answer)
            self.assertEqual(self.puzzle.remaining_attempts, remaining + 1)
            self.click("confirm")
            self.assertEqual(self.manager.get_remaining_attempts("t3_time_capsule"), remaining)
            if remaining:
                self.assertEqual(self.ui.result["message"].splitlines()[0], "密碼錯誤。")
                self.assertEqual(self.puzzle.dial_digits, list(map(int, answer)))
        self.assertEqual(self.game.game_state, GAME_OVER)
        self.assertEqual(self.game.game_over_reason, "time_loop_broken")
        self.assertTrue(self.interaction.retry_challenge())
        self.assertEqual(self.game.current_space, "T3")
        self.assertTrue(self.game.has_knowledge("number_0347"))
        self.open("t3_time_capsule")
        self.assertEqual(self.puzzle.dial_digits, [0] * 4)
        self.assertEqual(self.puzzle.remaining_attempts, 3)
        self.build(GameManager())
        self.game.enter_space("CH2_CORRIDOR")
        self.game.current_scene = "scene_13_anchor_terminal"
        for item in ("past_fragment", "present_fragment", "future_fragment"):
            self.game.add_item(item)
        self.game.complete_event("scene_13_started")
        self.game.scene13_anchor_slots.update({slot: slot + "_fragment" for slot in ("past", "present", "future")})
        self.game.complete_event("anchor_age_puzzle_ready")
        self.open("ch2_terminal")
        self.assertEqual(self.manager.get_failure_stage("anchor_age_verification"), "far")
        for field, value in (("past", "4"), ("present", "7"), ("future", "13")):
            self.puzzle.set_active_field(field)
            self.puzzle.append_input(value)
        for stage in ("middle", "near", "consumed"):
            self.puzzle.multi_input = {"past": "4", "present": "7", "future": "13"}
            self.interaction.submit_puzzle()
            self.assertEqual(self.manager.get_failure_stage("anchor_age_verification"), stage)
            self.assertEqual(self.puzzle.multi_input, {"past": "", "present": "", "future": ""})
        self.assertNotEqual(self.game.game_state, GAME_OVER)
        self.assertEqual(self.puzzle.last_result["status"], "final_failure_pending")
        self.assertEqual(self.puzzle.multi_input, {"past": "", "present": "", "future": ""})
        self.click("ack_failure")
        self.assertEqual(self.game.game_state, GAME_OVER)
        self.assertEqual(self.game.game_over_reason, "white_wall_consumed_corridor")


    def test_background_render_and_anonymous_interaction_prompt(self):
        layout = copy.deepcopy(self.layout)
        layout["spaces"]["T3"]["objects"]["test_background_object"] = {
            "x": 500, "y": 400, "width": 100, "height": 100,
            "render_mode": "background", "interaction_padding": 40,
            "asset": "fake.png", "overlay_asset": "fake_overlay.png"
        }
        ui = GameUI(layout, self.game_ui.levels, self.objects)
        manager = MapManager(copy.deepcopy(layout), ui, self.game)
        self.game.enter_space("T3")
        with patch.object(ui, "draw_asset", wraps=ui.draw_asset) as asset, \
                patch.object(ui, "draw_placeholder_rect", wraps=ui.draw_placeholder_rect) as placeholder, \
                patch.object(ui, "font_small", Mock(wraps=ui.font_small)) as font:
            rects = ui.draw_space(self.screen, self.game, (510, 410))
            self.assertIn("test_background_object", rects)
            self.assertFalse(any(call.args[1] in ("fake.png", "fake_overlay.png")
                                 for call in asset.call_args_list))
            placeholder.assert_not_called()
            font.render.assert_not_called()
        self.assertIn("test_background_object", manager.get_interaction_rects("T3", self.screen))
        spy = Mock(wraps=self.game_ui.font_small)
        fake_player = types.SimpleNamespace(rect=pygame.Rect(100, 100, 40, 40))
        prompt = home_function("draw_interaction_prompt", {
            "pygame": pygame, "objects": self.objects, "ui_layout": layout,
            "game": self.game, "game_ui": types.SimpleNamespace(font_small=spy),
            "player": fake_player
        })
        target = {"id": "test_background_object"}
        prompt(self.screen, target)
        self.assertEqual(spy.render.call_args.args[0], "[E] 互動")
        self.assertEqual(target["id"], "test_background_object")
        target = {"id": "t3_wardrobe"}
        prompt(self.screen, target)
        self.assertIn(self.objects["t3_wardrobe"]["name"], spy.render.call_args.args[0])
        for space, object_id in (("T0", "t0_windowsill"), ("T3", "t3_windowsill")):
            with self.subTest(space=space):
                self.game.enter_space(space)
                prompt(self.screen, {"id": object_id})
                self.assertEqual(spy.render.call_args.args[0], "[E] 互動：窗台")

    def test_t0_windowsill_data_keeps_search_reward_and_location(self):
        layout_objects = self.layout["spaces"]["T0"]["objects"]
        self.assertIn("t0_curtain", self.objects)
        self.assertIn("t0_curtain", layout_objects)
        windowsill = self.objects["t0_windowsill"]
        self.assertEqual(
            (windowsill["name"], windowsill["type"], windowsill["item"]),
            ("窗台", "searchable", "t0_diary_page_5"),
        )

    def test_windowsill_interaction_polygon(self):
        manager = MapManager(self.layout, self.game_ui, self.game)
        player = Player(0, 0, width=2, height=2)
        targets = InteractionTargetManager(self.layout, self.game_ui, self.game)
        for space, object_id in (("T0", "t0_windowsill"), ("T3", "t3_windowsill")):
            with self.subTest(space=space):
                self.game.enter_space(space)
                rect = manager.get_interaction_rects(space, self.screen)[object_id]
                self.assertEqual(rect, pygame.Rect(360, 150, 45, 47))
                original = manager.get_object_rects(space, self.screen)[object_id]
                self.assertEqual(original, pygame.Rect(293, 150, 201, 47))
                player.rect.center = (390, 175)
                self.assertTrue(targets.is_in_interaction_region(player, space, object_id, rect, self.screen))
                player.rect.center = (295, 153)
                self.assertTrue(player.rect.colliderect(original))
                self.assertFalse(player.rect.colliderect(rect))
                self.assertIsNone(targets.get_interaction_target(
                    player, space, {object_id: rect}, {object_id: rect}, self.screen
                ))

    def test_interaction_prefers_front_and_falls_back_to_nearest(self):
        self.game.enter_space("T0")
        player = Player(0, 0)
        player.rect.center = (100, 100)
        player.direction = 1
        targets = InteractionTargetManager(self.layout, self.game_ui, self.game)
        target_positions = {
            "near_behind": (99, 100), "straight_ahead": (180, 100),
            "near_diagonal": (135, 135), "outside_cone": (103, 104),
        }
        rects = {}
        for key, center in target_positions.items():
            rects[key] = pygame.Rect(0, 0, 10, 10)
            rects[key].center = center
        regions = {key: rect.inflate(180, 180) for key, rect in rects.items()}
        self.assertEqual(
            targets.get_interaction_target(player, "T0", rects, regions, self.screen)["id"], "near_diagonal"
        )
        fallback = {key: regions[key] for key in ("near_behind", "outside_cone")}
        self.assertEqual(
            targets.get_interaction_target(player, "T0", rects, fallback, self.screen)["id"], "near_behind"
        )
        self.assertIsNone(targets.get_interaction_target(player, "T0", rects, {}, self.screen))
        player.direction = 3
        self.assertEqual(
            targets.get_interaction_target(player, "T0", rects, regions, self.screen)["id"], "near_behind"
        )
        rects["same_center"] = pygame.Rect(95, 95, 10, 10)
        regions["same_center"] = rects["same_center"]
        self.assertEqual(
            targets.get_interaction_target(player, "T0", rects, regions, self.screen)["id"], "same_center"
        )

    def test_click_to_interact_with_time_door_and_rift(self):
        manager = MapManager(self.layout, self.game_ui, self.game)
        self.game.complete_event("t0_unlocked")
        for space, object_id, destination in (
            ("CH2_CORRIDOR", "door_t0", "T0"),
            ("A", "floor_rift_A", "C"),
        ):
            with self.subTest(object_id=object_id):
                self.game.enter_space(space)
                player = Player(0, 0)
                manager.place_player(player, space, self.screen)
                targets = InteractionTargetManager(self.layout, self.game_ui, self.game)
                navigation = NavigationController(
                    PathfindingManager(self.game_ui), player, self.game, targets, self.interaction
                )
                data = manager.build_space_runtime_data(space, self.screen)
                rects, regions = data["object_rects"], data["interaction_rects"]
                obstacles = list(data["collision_rects"].values())
                polygon = data["walkable_polygon"]
                navigation.navigate_to_click(
                    rects[object_id].center, self.screen, obstacles, polygon, rects, regions
                )
                self.assertEqual(navigation.pending_interaction, (space, object_id))
                self.assertEqual(self.game.current_space, space)
                for _ in range(400):
                    navigation.update_player(0.02, (), obstacles, polygon, self.screen, rects, regions)
                    if navigation.pending_interaction is None:
                        break
                if object_id == "door_t0":
                    self.assertEqual(self.game.game_state, DIALOGUE)
                    self.finish()
                    self.finish()
                else:
                    self.assertEqual(self.ui.mode, "rift")
                    self.click("enter")
                    self.assertEqual(self.interaction.pending_entry_rift, object_id)
                self.assertEqual(self.game.current_space, destination)
                self.assertIsNone(navigation.pending_interaction)

    def test_exploration_click_blocks_open_ui_and_uses_resized_object_geometry(self):
        self.game.enter_space("A")
        surface = pygame.Surface((1024, 768))
        viewport_rect = self.game_ui.get_space_viewport_rect(surface)
        viewport = self.game_ui.get_space_viewport_surface(surface)
        manager = MapManager(self.layout, self.game_ui, self.game)
        data = manager.build_space_runtime_data("A", viewport)
        player = Player(0, 0)
        manager.place_player(player, "A", viewport)
        targets = InteractionTargetManager(self.layout, self.game_ui, self.game)
        navigation = NavigationController(
            PathfindingManager(self.game_ui), player, self.game, targets, self.interaction
        )
        namespace = {
            "game": self.game, "ui_screen": "game", "UI_GAME": "game", "SPACE": SPACE,
            "ui_overlay": None, "interaction_ui": self.ui,
            "space_hud_buttons": {}, "game_ui": self.game_ui,
            "polygon_editor_controller": types.SimpleNamespace(active=False),
            "navigation_controller": navigation, "handle_hotbar_click": Mock(return_value=False),
        }
        home_function("can_navigate_scene", namespace)
        click = home_function("handle_exploration_click", namespace)
        rects, regions = data["object_rects"], data["interaction_rects"]
        target_rect = rects["floor_rift_A"]
        args = (
            target_rect.move(viewport_rect.x, viewport_rect.y).center,
            surface, list(data["collision_rects"].values()),
            data["walkable_polygon"], rects, regions, None, False,
        )
        with patch.object(self.interaction, "open_object", wraps=self.interaction.open_object) as open_object:
            for overlay in ("settings", "save"):
                namespace["ui_overlay"] = overlay
                click(*args)
            namespace["ui_overlay"] = None
            namespace["ui_screen"] = "codex"
            click(*args)
            namespace["ui_screen"] = "game"
            for state in (DIALOGUE, PASSWORD, GAME_OVER):
                self.game.game_state = state
                click(*args)
            self.game.game_state = SPACE
            self.ui.open_message("Test")
            click(*args)
            self.assertIsNone(player.mouse_target)
            self.assertIsNone(navigation.pending_interaction)
            open_object.assert_not_called()
        self.ui.close()
        original_viewport = self.game_ui.get_space_viewport_surface(self.screen)
        original_center = manager.get_object_rects("A", original_viewport)["floor_rift_A"].center
        self.assertFalse(rects["floor_rift_A"].collidepoint(original_center))
        click(*args)
        self.assertEqual(navigation.pending_interaction, ("A", "floor_rift_A"))

    def test_interaction_rect_extends_twenty_base_pixels_from_collision_or_image(self):
        manager = MapManager(self.layout, self.game_ui, self.game)
        runtime = manager.build_space_runtime_data("T0", self.screen)
        for object_id, base in (
            ("t0_child_safe", runtime["collision_rects"]["t0_safe_body"]),
            ("t0_exit_door", runtime["object_rects"]["t0_exit_door"]),
        ):
            with self.subTest(object_id=object_id):
                self.assertEqual(runtime["interaction_rects"][object_id], base.inflate(40, 40))

    def test_corridor_return_spawns_are_independent_of_door_positions(self):
        corridor = self.layout["spaces"]["CH2_CORRIDOR"]
        expected = {
            "door_t0": ((201, 229), (139, 239)),
            "door_t3": ((201, 53), (139, 52)),
            "door_t7": ((201, 431), (140, 436)),
        }
        for door, (spawn, position) in expected.items():
            with self.subTest(door=door):
                self.assertEqual(corridor["entry_spawns"][door], {
                    "x": spawn[0], "y": spawn[1], "direction": 1,
                })
                layout = corridor["objects"][door]
                self.assertEqual((layout["x"], layout["y"]), position)

    def test_space_change_places_player_and_hides_only_first_frame(self):
        place = home_function("place_player_on_space_change", {})
        manager = MapManager(self.layout, self.game_ui, self.game)
        player = Player(0, 0)
        cases = (
            ("A", "B", "wardrobe_rift", None),
            ("A", "C", "floor_rift_A", None),
            ("B", "A", "floor_rift_B", None),
            ("B", "C", "ceiling_rift", None),
            ("C", "A", "rift_C_A", None),
            ("C", "B", "rift_C_B", None),
            ("CH2_CORRIDOR", "T0", None, None),
            ("T0", "CH2_CORRIDOR", None, "door_t0"),
            ("CH2_CORRIDOR", "T7", None, None),
            ("T7", "CH2_CORRIDOR", None, "door_t7"),
            ("CH2_CORRIDOR", "T3", None, None),
            ("T3", "CH2_CORRIDOR", None, "door_t3"),
        )
        for source, target, rift, door in cases:
            with self.subTest(source=source, target=target):
                spawn = manager.get_spawn_layout(target, rift)
                if door:
                    spawn.update(manager.get_object_entry_spawn(target, door))
                expected = self.game_ui.scale_rect(self.screen, spawn).center
                manager.place_player(player, source, self.screen)
                player.direction = 3
                player.set_mouse_target((10, 10))
                keys = {pygame.K_w}
                self.interaction.pending_entry_rift = rift
                self.interaction.pending_entry_object = door
                with patch.object(manager, "place_player", wraps=manager.place_player) as placement:
                    self.assertTrue(place(target, source, manager, player, self.screen, self.interaction, keys))
                    self.assertEqual(player.rect.center, expected)
                    expected_direction = 1 if door else 2 if target in ("T0", "T7", "T3") else 3
                    self.assertEqual(player.direction, expected_direction)
                    self.assertFalse(keys)
                    self.assertIsNone(player.mouse_target)
                    self.assertIsNone(self.interaction.pending_entry_rift)
                    self.assertIsNone(self.interaction.pending_entry_object)
                    self.assertFalse(place(target, target, manager, player, self.screen, self.interaction, keys))
                    placement.assert_called_once_with(player, target, self.screen, rift, door)

    def test_first_choice_spawns_at_scaled_center_facing_left(self):
        manager = MapManager(self.layout, self.game_ui, self.game)
        place = home_function("place_player_on_space_change", {})
        for space in ("A", "B", "C"):
            for size in ((800, 600), (1024, 768), (1200, 900)):
                with self.subTest(space=space, size=size):
                    self.story.start_first_choice()
                    self.story.start_choice_result(self.dialogues["scene_04_choice"]["options"][space])
                    self.finish()
                    self.assertEqual(self.game.current_space, space)
                    self.assertEqual(self.interaction.pending_entry_rift, f"first_choice_{space.lower()}")
                    surface = pygame.Surface(size)
                    player = Player(0, 0)
                    self.assertTrue(place(space, None, manager, player, surface, self.interaction, set()))
                    self.assertEqual(player.rect.center, (210 * size[0] // 800, 337 * size[1] // 600))
                    self.assertEqual(player.direction, 3)
                    self.assertIsNone(self.interaction.pending_entry_rift)

    def test_chapter1_rift_spawn_coordinates(self):
        expected = {
            "A": {"floor_rift_B": (470, 350), "rift_C_A": (190, 405)},
            "B": {"wardrobe_rift": (220, 350), "rift_C_B": (450, 130)},
            "C": {"floor_rift_A": (115, 380), "ceiling_rift": (480, 280)},
        }
        for space, rifts in expected.items():
            spawns = self.layout["spaces"][space]["entry_spawns"]
            for rift, (x, y) in rifts.items():
                self.assertEqual(spawns[rift], {"x": x, "y": y})

    def test_time_room_dialogues_once_and_ashes_on_every_entry(self):
        self.game.complete_event("t0_unlocked")
        self.story.enter_t0()
        self.expect_dialogue("scene_10_entry")
        self.finish()
        self.story.return_to_chapter2_corridor()
        dialogue_count = self.dialogue.start.call_count
        self.story.enter_t0()
        self.assertEqual(self.dialogue.start.call_count, dialogue_count)
        self.assertEqual(self.game.game_state, SPACE)
        self.assertTrue(self.game.has_event("scene_10_entered_once"))

        self.game.complete_event("t7_unlocked")
        self.story.enter_t7()
        self.expect_dialogue("scene_11_circuit_intro")
        self.story.complete_t7_circuit()
        self.expect_dialogue("scene_11_entry")
        self.finish()
        self.story.return_to_chapter2_corridor()
        dialogue_count = self.dialogue.start.call_count
        self.story.enter_t7()
        self.assertEqual(self.dialogue.start.call_count, dialogue_count)
        self.assertEqual(self.game.game_state, SPACE)
        self.assertTrue(self.game.has_event("scene_11_entered_once"))

        items = ("rubbing_paper", "pencil", "t7_letter")
        record_t7_prerequisites(self.game)
        self.game.complete_event("t3_unlocked")
        for item in items:
            self.game.add_item(item)
        self.story.enter_t3()
        self.expect_dialogue("scene_12_entry")
        self.assertFalse(set(items) & set(self.game.inventory))
        self.finish()
        self.story.return_to_chapter2_corridor()
        for item in items:
            self.game.add_item(item)
        dialogue_count = self.dialogue.start.call_count
        self.story.enter_t3()
        self.assertEqual(self.dialogue.start.call_count, dialogue_count)
        self.assertEqual(self.game.game_state, SPACE)
        self.assertFalse(set(items) & set(self.game.inventory))
        self.assertTrue(set(items) <= self.game.chapter2_time.ashed)
        self.assertTrue(self.game.has_event("scene_12_entered_once"))

    def test_fixed_window_ignores_requested_sizes(self):
        fixed = (800, 600)
        surface = pygame.Surface(fixed)
        display = Mock()
        display.get_window_size.return_value = fixed
        guard = home_function("ensure_fixed_window", {
            "pygame": types.SimpleNamespace(display=display), "screen": surface, "FIXED_WINDOW_SIZE": fixed,
        })
        for size in ((1200, 600), (800, 900), (1024, 768), fixed, (301, 195),
                     (1001, 768), (835, 704), (1432, 477)):
            display.get_window_size.return_value = size
            display.set_mode.reset_mock()
            display.set_mode.return_value = surface
            guard()
            if size == fixed:
                display.set_mode.assert_not_called()
            else:
                display.set_mode.assert_called_once_with(fixed)

    def test_dialogue_background_can_hide_player_without_hiding_space(self):
        player = Mock(rect=pygame.Rect(32, 48, 20, 20))
        game_ui = Mock(wraps=self.game_ui)
        game_ui.draw_space = Mock()
        self.game.enter_space("T0")
        draw = home_function("draw_dialogue_background", {
            "game": self.game, "game_ui": game_ui, "player": player,
            "dialogue_controller": types.SimpleNamespace(dialogue_id="scene_10_entry"),
            "draw_t7_power_outage_overlay": home_function(
                "draw_t7_power_outage_overlay", {
                    "game": self.game, "pygame": pygame, "story_manager": self.story,
                }
            ),
        })
        original = player.rect.copy()
        point = self.game_ui.viewport_to_screen((7, 11), self.screen)
        self.assertTrue(draw(self.screen, point, draw_player=False))
        viewport, game, mouse = game_ui.draw_space.call_args.args
        self.assertIs(viewport.get_parent(), self.screen)
        self.assertEqual(viewport.get_offset(), self.game_ui.get_space_viewport_rect(self.screen).topleft)
        self.assertIs(game, self.game)
        self.assertEqual(mouse, (7, 11))
        player.draw.assert_not_called()
        draw(self.screen, point)
        player.draw.assert_called_once_with(game_ui.draw_space.call_args.args[0])
        self.assertEqual(player.rect, original)

    def test_exploration_dialogue_preserves_sidebar_and_separates_skip_from_sound(self):
        screen = pygame.Surface((640, 480))
        self.game.enter_space("T0")
        ui = self.game_ui
        buttons = ui.draw_space_hud(screen, self.game)
        ui.draw_hotbar(screen, self.game, 0, 0, (-1, -1))
        sidebar = screen.subsurface(ui.get_sidebar_rect(screen))
        before = pygame.image.tobytes(sidebar, "RGB")
        self.dialogue.start("scene_10_entry", [{"speaker": "黎念", "text": "這裡是病房。"}])
        draw_dialogue_box(
            screen, self.dialogue, ui.font_ui, ui.font_ui,
            area=ui.get_space_available_rect(screen.get_size()),
        )
        self.assertEqual(pygame.image.tobytes(sidebar, "RGB"), before)
        skip = ui.draw_skip_dialogue_button(screen, (-1, -1), has_hud=True)
        self.assertFalse(skip.colliderect(buttons["sound"]))
        self.assertFalse(skip.colliderect(buttons["settings"]))

    def test_data_references_and_pending_runtime_exclusion(self):
        represented = set()
        for space, layout in self.layout["spaces"].items():
            represented.update(layout.get("objects", {}))
            represented.update(layout.get("pending_objects", {}))
            for object_id, rect in layout.get("objects", {}).items():
                self.assertIn(object_id, self.objects)
                self.assertGreater(rect["width"], 0)
                self.assertGreater(rect["height"], 0)
        nested = {child for obj in self.objects.values() for child in obj.get("contents", [])}
        for object_id, data in self.objects.items():
            if data.get("space"):
                self.assertIn(object_id, represented | nested)
        for space, parent, children in (
            ("T0", "t0_desk", {"t0_diary"}),
            ("T7", "t7_desk", {"t7_letter", "t7_desk_drawer"}),
        ):
            world_objects = self.layout["spaces"][space]["objects"]
            self.assertIn(parent, world_objects)
            self.assertFalse(children & world_objects.keys())
        manager = MapManager(copy.deepcopy(self.layout), self.game_ui, self.game)
        for space, layout in self.layout["spaces"].items():
            active = manager.get_object_rects(space, self.screen)
            self.assertFalse(set(active) & set(layout.get("pending_objects", {})))
        mapping = {"t0_bedside_drawer": "t0_bedside_drawer", "t0_diary": "t0_diary_restore",
                   "t0_child_safe": "t0_child_safe", "t7_desk_drawer": "t7_desk_drawer",
                   "t3_time_capsule": "t3_time_capsule"}
        for object_id, puzzle_id in mapping.items():
            self.assertEqual(self.objects[object_id]["puzzle_id"], puzzle_id)
            self.assertIn(puzzle_id, self.puzzles)
        self.assertIn("anchor_age_verification", self.puzzles)
        tree = ast.parse((ROOT / "managers/story_manager.py").read_text(encoding="utf-8"))
        ids = [n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call)
               and isinstance(n.func, ast.Attribute) and n.func.attr == "start_dialogue"
               and n.args and isinstance(n.args[0], ast.Constant)]
        for dialogue_id in ids:
            self.assertIn(dialogue_id, self.dialogues)


if __name__ == "__main__":
    unittest.main()
