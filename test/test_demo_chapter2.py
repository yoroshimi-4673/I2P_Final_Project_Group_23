"""整章控制器流程與個別 Demo 狀態驗收。"""
from pathlib import Path
from tempfile import gettempdir
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from test import test_chapter2_flow as flow
from controllers.navigation_controller import NavigationController
from controllers.codex_controller import CodexController
from controllers.save_controller import SaveController
from game_states import DIALOGUE, GAME_OVER, PASSWORD, SPACE, SUCCESS
from managers import save_manager
from managers.game_manager import ANCHOR_FRAGMENT_TARGETS, GameManager
from managers.interaction_manager import enter_door
from managers.interaction_target_manager import InteractionTargetManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from ui.demo_ending import DemoEnding
from ui.story_dialogue_box import StoryDialogueBox

pygame = flow.pygame
CORRIDOR = "CH2_CORRIDOR"
AGE = "anchor_age_verification"


class DemoChapter2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = f = flow.Chapter2FlowTests()
        f.screen = self.screen
        f.setUp()
        self.game = f.game
        self.ending = DemoEnding()
        self.saves = SaveController(game=f.game, dialogue_controller=f.dialogue, story_manager=f.story)
        self.env = dict(game=f.game, story_manager=f.story, dialogue_controller=f.dialogue,
                        interaction_controller=f.interaction, interaction_ui=f.ui, SPACE=SPACE,
                        pygame=pygame, screen=f.screen, save_controller=self.saves, gm_trial_mode=False,
                        demo_ending=self.ending, game_ui=f.game_ui)
        for name in ("draw_dialogue_background", "finish_dialogue_and_open_ready_puzzle",
                     "advance_current_dialogue", "skip_current_dialogue"):
            flow.home_function(name, self.env)
        f.finish = self.env["finish_dialogue_and_open_ready_puzzle"]
        f.advance = self.env["advance_current_dialogue"]
        self.skip = self.env["skip_current_dialogue"]
        f.story.start_chapter2_demo()

    def assert_d_locked(self):
        self.assertEqual(enter_door(self.game, "door_d", self.f.objects)["status"], "door_locked")

    def drag(self, fragment, slot):
        f = self.f
        buttons = f.ui.draw(self.screen, (0, 0))
        self.assertTrue(f.interaction.start_anchor_drag(buttons, buttons["fragment:" + fragment].center))
        f.interaction.finish_anchor_drag(buttons, buttons["slot:" + slot].center)

    def ready_age_fixture(self):
        # 局部重試測試只建立必要前置狀態
        f = self.f
        self.skip()
        self.game.current_scene = "scene_13_anchor_terminal"
        for event in ("scene_13_started", "ch2_terminal_rules_seen", "anchor_fragments_placed",
                      "anchor_age_puzzle_ready", "anchor_age_ui_opened", "t3_completed"):
            self.game.complete_event(event)
        for fragment, slot in ANCHOR_FRAGMENT_TARGETS.items():
            self.game.add_item(fragment)
            self.game.scene13_anchor_slots[slot] = fragment
        self.game.solve_puzzle("t0_diary_restore")
        self.game.add_item("t3_note")
        f.open("ch2_terminal")
        self.assertEqual(f.ui.mode, "multi_input")

    def submit_age(self, future):
        for field, value in (("past", "4"), ("present", "7"), ("future", future)):
            self.f.click("field:" + field)
            for digit in value:
                self.f.click(digit)
        self.f.click("submit")

    def test_demo_restart_discards_circuit(self):
        puzzle = self.f.puzzle
        puzzle.open_puzzle("t7_circuit")
        first = self.game.t7_circuit_board
        self.assertIsNotNone(first)
        puzzle.close_puzzle()
        self.f.story.start_chapter2_demo()
        self.assertIsNone(self.game.t7_circuit_board)
        puzzle.open_puzzle("t7_circuit")
        self.assertIsNot(self.game.t7_circuit_board, first)
        self.assertTrue(self.game.demo_mode)
        with self.assertRaises(ValueError):
            save_manager.save_game(self.game, 1)
        self.assertFalse(self.saves.autosave_active_slot(self.screen.get_size()))

    def test_demo_start_and_opening_skip(self):
        f = self.f
        self.assertEqual((self.game.current_space, self.game.current_scene, self.game.game_state),
                         (CORRIDOR, "scene_09_corridor", SPACE))
        self.assertTrue(self.game.demo_mode)
        self.assertEqual(self.game.story_events, ["t0_unlocked"])
        self.assertEqual(self.game.inventory, [])
        self.assertEqual(self.game.solved_puzzles, [])
        self.assertEqual(f.puzzle.anchor_slots, dict(past=None, present=None, future=None))
        self.assert_d_locked()
        self.assertTrue(f.story.chapter2_entry_playing)
        ui = StoryDialogueBox(f.game_ui)
        self.assertIn("skip", ui.draw(self.screen, f.dialogue))
        self.skip()
        self.assertEqual(self.game.game_state, SPACE)
        self.assertFalse(f.story.chapter2_entry_playing)
        self.assertEqual(self.game.story_events, ["t0_unlocked"])

    def test_terminal_polygon_e_and_click_navigation_at_four_sizes(self):
        f = self.f
        points = ((353, 253), (353, 353), (443, 353), (443, 253))
        self.assertEqual(tuple(map(tuple, f.layout["spaces"][CORRIDOR]["collision_zones"]
                                         ["ch2_terminal_body"]["polygon"])), points)
        maps = MapManager(f.layout, f.game_ui, self.game)
        targets = InteractionTargetManager(f.layout, f.game_ui, self.game)
        self.addCleanup(pygame.display.set_mode, (800, 600))
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            with self.subTest(size=size):
                f.story.start_chapter2_demo()
                f.ui.close()
                display = pygame.display.set_mode(size, pygame.RESIZABLE)
                self.assertEqual(pygame.display.get_window_size(), size)
                viewport = f.game_ui.get_space_viewport_surface(display)
                runtime = maps.build_space_runtime_data(CORRIDOR, viewport)
                objects, interactions = runtime["object_rects"], runtime["interaction_rects"]
                polygon = runtime["walkable_polygon"]
                terminal = runtime["collision_polygons"]["ch2_terminal_body"]
                convert = lambda point: f.game_ui.base_to_viewport(point, viewport)
                self.assertEqual(terminal.points, tuple(map(convert, points)))
                self.assertNotIn("ch2_terminal_body", runtime["collision_rects"])
                self.assertFalse(terminal.colliderect(pygame.Rect(*convert((332, 273)), 2, 2)))
                self.assertTrue(terminal.colliderect(pygame.Rect(*convert((400, 300)), 2, 2)))
                old_range = dict(x=320, y=236, width=160, height=128)
                expected = f.game_ui.scale_rect(viewport, old_range).inflate(
                    2 * f.game_ui.scale_x(viewport, 20), 2 * f.game_ui.scale_y(viewport, 20))
                self.assertEqual(interactions["ch2_terminal"], expected)
                player = Player(0, 0)
                maps.place_player(player, CORRIDOR, viewport)
                obstacles = [*runtime["collision_rects"].values(), *runtime["collision_polygons"].values()]
                self.assertTrue(player.is_footprint_walkable(player.rect.center, obstacles, polygon))
                for _ in range(12):
                    player.update(1 / 60, {pygame.K_d}, obstacles, *viewport.get_size(), polygon)
                    target = targets.get_interaction_target(player, CORRIDOR, objects, interactions, viewport)
                    if target and target["id"] == "ch2_terminal":
                        break
                self.assertEqual(target["id"], "ch2_terminal")
                self.assertTrue(f.story.chapter2_entry_playing)
                f.open(target["id"])
                self.assertEqual(f.dialogue.dialogue_id, "scene_09_terminal")
                f.story.start_chapter2_demo()
                player.rect.center = convert((280, 430))
                player.position.update(player.rect.topleft)
                navigator = NavigationController(PathfindingManager(f.game_ui), player, self.game,
                                                 targets, f.interaction)
                navigator.navigate_to_click(objects["ch2_terminal"].center, viewport, obstacles,
                                            polygon, objects, interactions)
                self.assertEqual(navigator.pending_interaction, (CORRIDOR, "ch2_terminal"))
                for _ in range(180):
                    navigator.update_player(1 / 60, set(), obstacles, polygon, viewport, objects, interactions)
                    if navigator.pending_interaction is None:
                        break
                self.assertEqual(f.dialogue.dialogue_id, "scene_09_terminal")
                self.assertTrue(player.is_footprint_walkable(player.rect.center, obstacles, polygon))

    def test_rules_require_all_seven_lines_in_both_modes(self):
        f = self.f
        for demo in (True, False):
            with self.subTest(demo=demo):
                self.game.reset_game()
                f.story.reset_story_state()
                self.game.demo_mode = demo
                f.story.start_chapter2()
                f.open("ch2_terminal")
                expected = [dict(line) for line in f.dialogues["scene_09_terminal"]]
                expected[-1]["text"] = "T+0 已開啟。尚未解鎖：T+7、T-3。先進入已開啟的時間門，依房內線索解鎖後續時間。"
                self.assertEqual(f.dialogue.lines, expected)
                self.assertEqual(len(f.dialogue.lines), 7)
                self.assertNotIn("skip", StoryDialogueBox(f.game_ui).draw(self.screen, f.dialogue))
                f.finish()
                for index in range(7):
                    self.skip()
                    self.assertEqual(f.dialogue.current_index, index)
                    self.assertFalse(self.game.has_event("ch2_terminal_rules_seen"))
                    self.assertEqual(f.dialogue.advance(skip_pages=True), "line_completed")
                    f.advance()
                self.assertTrue(self.game.has_event("ch2_terminal_rules_seen"))
                self.assertEqual(f.ui.mode, "anchor_fragments")
                self.assertFalse(any(key.startswith("fragment:") for key in f.ui.draw(self.screen, (0, 0))))
                f.click("close")
                f.open("ch2_terminal")
                self.assertEqual(f.ui.mode, "anchor_fragments")
                f.click("close")

    def test_early_fragments_and_story_gate(self):
        f = self.f
        f.open("ch2_terminal")
        f.read_current_dialogue()
        self.assertEqual(f.puzzle.place_anchor_fragment("past_fragment", "past")["status"], "fragment_missing")
        for fragment, slot in (("present_fragment", "present"), ("future_fragment", "future")):
            self.game.add_item(fragment)
            self.drag(fragment, "past")
            self.assertIsNone(f.puzzle.anchor_slots["past"])
            self.drag(fragment, slot)
            f.click("close")
            self.game.enter_space("T0")
            f.story.return_to_chapter2_corridor()
            f.open("ch2_terminal")
            self.assertEqual(f.puzzle.anchor_slots[slot], fragment)
        self.game.add_item("past_fragment")
        self.drag("past_fragment", "past")
        self.assertFalse(self.game.has_event("anchor_age_puzzle_ready"))
        self.assertFalse(f.manager.can_attempt(AGE))
        self.assert_d_locked()
        self.game.enter_space("T3")
        self.game.complete_event("t3_completed")
        self.game.complete_event("t3_0347_carved")
        f.story.return_to_chapter2_corridor()
        f.read_current_dialogue()
        self.assertTrue(self.game.anchor_fragments_are_placed())
        f.open("ch2_terminal")
        f.read_current_dialogue()
        self.assertEqual(f.ui.mode, "multi_input")
        self.assert_d_locked()

    def test_demo_retry_preserves_progress_then_verifies(self):
        f = self.f
        self.ready_age_fixture()
        original = (list(self.game.inventory), list(self.game.discovered_items),
                    list(self.game.story_events), list(self.game.solved_puzzles),
                    dict(self.game.scene13_anchor_slots), self.game.current_scene,
                    self.game.chapter, self.game.reset_generation)
        with patch.object(save_manager, "_write_slot") as write:
            for _ in range(2):
                for remaining in (2, 1, 0):
                    self.submit_age("13")
                    self.assertEqual(f.manager.get_remaining_attempts(AGE), remaining)
                    self.assertNotEqual(self.game.game_state, GAME_OVER)
                    self.assert_d_locked()
                self.assertEqual(f.puzzle.last_result["status"], "final_failure_pending")
                f.click("ack_failure")
                self.assertEqual(self.game.game_state, GAME_OVER)
                self.assertTrue(f.interaction.retry_demo_anchor())
                self.assertFalse(f.interaction.retry_demo_anchor())
                self.assertTrue(self.game.demo_mode)
                self.assertIsNone(self.game.game_over_reason)
                self.assertEqual(f.manager.get_remaining_attempts(AGE), 3)
                self.assertEqual((self.game.current_space, self.game.game_state, f.ui.mode),
                                 (CORRIDOR, PASSWORD, "multi_input"))
                self.assertEqual(f.puzzle.multi_input, dict(past="", present="", future=""))
                self.assertEqual(f.puzzle.active_field_id, "past")
                self.assertEqual(f.puzzle.last_result["status"], "input_required")
                self.assertEqual((self.game.inventory, self.game.discovered_items, self.game.story_events,
                                  self.game.solved_puzzles, self.game.scene13_anchor_slots, self.game.current_scene,
                                  self.game.chapter, self.game.reset_generation),
                                 original)
                self.assert_d_locked()
            write.assert_not_called()
        self.submit_age("14")
        f.read_current_dialogue()
        self.assertEqual(enter_door(self.game, "door_d", f.objects)["status"], "scene_transition")

    def test_formal_age_failure_cannot_use_demo_retry(self):
        self.ready_age_fixture()
        self.game.demo_mode = False
        for _ in range(3):
            self.submit_age("13")
        self.f.click("ack_failure")
        self.assertFalse(self.f.interaction.retry_demo_anchor())
        self.assertEqual(self.game.game_state, GAME_OVER)
        self.assert_d_locked()
        self.assertTrue(self.f.interaction.retry_challenge())
        self.assertEqual(self.f.manager.get_remaining_attempts(AGE), 3)
        self.assertTrue(self.game.anchor_fragments_are_placed())
        self.submit_age("14")
        self.f.read_current_dialogue()
        self.assertTrue(self.game.anchor_verification_complete())

    def test_full_demo_route_and_ending(self):
        f = self.f
        f.play_chapter2_to_anchor()
        self.assertIsNone(self.ending.elapsed)
        f.open("ch2_terminal")
        self.assertEqual(f.ui.mode, "anchor_fragments")
        with patch.object(f.ui, "draw_multiline_text", wraps=f.ui.draw_multiline_text) as text:
            buttons = f.ui.draw(self.screen, (0, 0))
        self.assertEqual(text.call_args.args[1], "錨點驗證通過。 D 空間已解鎖。")
        self.assertEqual(set(buttons), {"close"})
        target = buttons["close"]
        self.assertFalse(f.interaction.start_anchor_drag({"fragment:past_fragment": target}, target.center))
        self.assertEqual(f.puzzle.place_anchor_fragment("past_fragment", "past")["status"], "anchor_read_only")
        f.click("close")
        f.open("door_d")
        f.click("enter")
        self.assertEqual(self.game.current_scene, "scene_14")
        self.skip()
        for _ in range(6):
            f.advance()
        self.assertEqual(self.game.game_state, DIALOGUE)
        self.assertIsNone(self.ending.elapsed)
        f.finish()
        self.assertEqual(self.game.game_state, DIALOGUE)
        f.read_current_dialogue()
        self.assertEqual((self.game.current_scene, self.game.game_state), ("demo_end", SUCCESS))
        self.assertEqual(self.ending.elapsed, 0)
        self.assertFalse(f.story.start_chapter3())
        initial_frame = self.ending.background
        self.assertEqual(initial_frame.get_at((0, 0))[:3], (12, 22, 48))
        self.ending.start(pygame.Surface((10, 10)))
        self.assertIs(self.ending.background, initial_frame)
        self.addCleanup(pygame.display.set_mode, (800, 600))
        resized = pygame.display.set_mode((1200, 900), pygame.RESIZABLE)
        for delta in (0.5, 0.5, 0.5, 0.8, 0.2):
            self.ending.update(delta)
            self.assertEqual(self.ending.draw(resized, (0, 0), f.game_ui), {})
        self.ending.update(0.3)
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            with self.subTest(ending_window=size):
                resized = pygame.display.set_mode(size, pygame.RESIZABLE)
                buttons = self.ending.draw(resized, (0, 0), f.game_ui)
                self.assertEqual(set(buttons), {"settings", "codex", "menu"})
                self.assertTrue(all(resized.get_rect().contains(rect) for rect in buttons.values()))
        self.assertIsNone(self.ending.background)
        self.ending.start(initial_frame)
        self.assertTrue(self.ending.ready)
        self.env.update(ui_screen="game", UI_CODEX="codex", ui_overlay=None,
                        codex_controller=CodexController(Mock()))
        open_codex = flow.home_function("open_codex", self.env)
        close_codex = flow.home_function("close_codex", self.env)
        for from_settings in (False, True):
            open_codex(from_settings=from_settings)
            self.assertEqual(self.env["ui_screen"], "codex")
            close_codex()
            self.assertEqual(self.env["ui_screen"], "game")
            self.assertEqual(self.env["ui_overlay"], "settings" if from_settings else None)
            self.assertTrue(self.ending.ready)

    def test_save_isolation_exit_and_formal_restart(self):
        f = self.f
        tmp = Path(gettempdir()) / f"i2p-demo-test-{uuid4().hex}"
        tmp.mkdir()
        self.addCleanup(tmp.rmdir)
        self.addCleanup((tmp / "slot_1.json").unlink, missing_ok=True)
        with (patch.object(save_manager, "SAVE_DIR", tmp),
              patch.object(save_manager, "LEGACY_SAVE_PATH", tmp / "legacy.json")):
            formal = GameManager()
            save_manager.save_game(formal, 1)
            path = save_manager.get_save_path(1)
            frozen = path.read_bytes()
            self.saves.active_save_slot = 1
            for action in (("save", 1), ("save", 2), ("reset", 1), ("load", 1)):
                self.assertIsNone(self.saves.execute_action(action))
            self.assertFalse(self.saves.autosave_active_slot(self.screen.get_size()))
            with self.assertRaises(ValueError):
                save_manager.save_game(self.game, 2)
            self.assertFalse(save_manager.load_game(self.game, 1))
            self.assertEqual(path.read_bytes(), frozen)
            self.assertEqual(list(tmp.iterdir()), [path])
            self.game.add_item("past_fragment")
            self.env.update(reset_gameplay_ui=Mock(), hotbar_controller=Mock(), settings_controller=Mock(),
                            polygon_editor_controller=Mock(), UI_GAME="game", UI_MENU="menu",
                            choice_controller=f.story.choice_controller)
            for name in ("reset_demo_ui", "leave_chapter2_demo", "start_chapter2_demo", "start_new_game"):
                flow.home_function(name, self.env)
            self.ending.start(pygame.Surface((10, 10)))
            self.env["leave_chapter2_demo"]()
            self.assertEqual(self.env["ui_screen"], "menu")
            self.assertFalse(self.game.demo_mode)
            self.assertEqual(self.game.inventory, [])
            self.assertIsNone(self.ending.elapsed)
            self.env["start_chapter2_demo"]()
            self.assertEqual(self.game.current_space, CORRIDOR)
            self.assertEqual(self.game.story_events, ["t0_unlocked"])
            self.env["start_new_game"]()
            self.assertEqual((self.game.current_scene, self.game.game_state), ("intro", DIALOGUE))
            self.assertFalse(self.game.demo_mode)
            self.assertTrue(save_manager.load_game(self.game, 1))
