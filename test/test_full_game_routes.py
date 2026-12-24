"""從正式開始入口連續驗證四個結局及七條路線。"""
import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.save_controller import SaveController
from game_states import DIALOGUE, SPACE, SUCCESS
from managers import save_manager
from story.chapter4_story import B_COMPLETE, COMPLETE
from mechanisms.chapter4.day_cycle import ACTIVITIES, EMBLEMS
from managers.ending_manager import EndingManager
from story.final_story import C_COMPLETE, D_COMPLETE
from mechanisms.chapter4.lab_investigation import INVESTIGATIONS, PALM
from mechanisms.chapter4.zero_investigation import PHOTO
from test import test_chapter2_flow as flow
from test.test_parkour import traverse
from ui.dialogue_ui import ChoiceController
from ui.demo_ending import DemoEnding
from ui.story_dialogue_box import StoryDialogueBox

pygame = flow.pygame


class FullGameRoutes(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        pygame.font.init()
        self.addCleanup(pygame.quit)
        self.f = f = flow.Chapter2FlowTests()
        f.screen = pygame.display.set_mode((800, 600))
        f.setUp()
        self.game, self.story = f.game, f.story
        self.story.choice_controller = ChoiceController()
        self.chapter = self.story.chapter4
        tmp = Path(gettempdir()) / f"i2p-qa-{uuid4().hex}"
        tmp.mkdir()
        self.archive = EndingManager(tmp / "endings.json")
        self.addCleanup(tmp.rmdir)
        self.addCleanup(self.archive.path.unlink, missing_ok=True)
        self.addCleanup((tmp / "slot_1.json").unlink, missing_ok=True)
        self.enterContext(patch.object(save_manager, "SAVE_DIR", tmp))
        self.settings = Mock(autosave_enabled=True)
        saves = SaveController(game=self.game, dialogue_controller=f.dialogue,
                               story_manager=self.story, settings=self.settings)
        env = dict(game=self.game, story_manager=self.story, SPACE=SPACE,
                   interaction_controller=f.interaction, ending_manager=self.archive,
                   screen=f.screen, gm_trial_mode=False, save_controller=saves, ZERO_PHOTO=PHOTO,
                   UI_GAME="game", reset_gameplay_ui=Mock(), hotbar_controller=Mock(),
                   demo_ending=DemoEnding())
        env["finish_dialogue_and_open_ready_puzzle"] = flow.home_function(
            "finish_dialogue_and_open_ready_puzzle", env)
        env.update(dialogue_controller=f.dialogue, game_ui=f.game_ui,
                   story_dialogue_box=StoryDialogueBox(f.game_ui))
        f.dialogue.page_limit = flow.home_function("story_dialogue_page_end", env)
        self.advance = flow.home_function("advance_current_dialogue", env)
        f.finish = self.read_dialogue
        saves.execute_action(("new", 1), start_new_game=flow.home_function("start_new_game", env))

    def read_dialogue(self):
        # 逐句操作直到原段落完成並觸發回呼
        lines = self.f.dialogue.lines
        # 每頁至少呈現一個字再推進對話
        limit = 2 * sum(max(1, len(line.get("text", ""))) for line in lines)
        for _ in range(limit + 1):
            if self.game.game_state != DIALOGUE or self.f.dialogue.lines is not lines:
                return
            if self.f.ui.notification and self.f.ui.mode == "item_notification":
                self.f.click("ok")
            self.advance()
        self.fail(f"對話未結束：{self.game.current_scene}")

    def drain_dialogues(self):
        for _ in range(12):
            if self.game.game_state != DIALOGUE or not self.f.dialogue.lines:
                return
            self.read_dialogue()
        self.fail(f"對話鏈未結束：{self.game.current_scene}")

    def choose(self, scene, key):
        self.assertEqual(self.game.current_scene, scene)
        option = dict(self.story.dialogues[scene]["options"][key], id=key)
        self.story.start_choice_result(option)
        if scene == "scene_19_choice":
            self.read_dialogue()  # Check AS-08 before the first chapter-four checkpoint.
        else:
            self.drain_dialogues()

    def interact(self, target, action):
        self.f.open(target)
        self.f.click(action)

    def reach_chapter4(self, route):
        self.drain_dialogues()
        self.choose("scene_04_choice", "A")
        self.interact("wardrobe_rift", "enter")
        self.assertEqual(self.game.current_space, "B")
        self.interact("ceiling_rift", "enter")
        self.f.enter_chapter2_from_chapter1_exit()
        self.f.play_chapter2_to_anchor()
        self.interact("door_d", "enter")
        self.drain_dialogues()
        self.assertEqual(save_manager.get_save_path(1).exists(), self.settings.autosave_enabled)
        self.assertEqual(self.game.current_space, "D1")
        self.assertTrue(self.game.has_event("chapter_2_completed"))
        self.drain_dialogues()
        for target, action in (
            ("d1_bed", "enter"), ("d_valve", "operate"), ("d3_valve_rift", "enter"),
            ("d_tank", "operate"), ("d2_cabinet", "enter"), ("d_sink", "operate"),
            ("d_sink", "operate"), ("d1_bed", "enter"), ("d_valve", "operate"),
            ("d_white_door", "operate"),
        ):
            self.interact(target, action)
        self.drain_dialogues()
        for _ in range(2):
            self.f.click("present")
            self.drain_dialogues()
        self.choose("scene_18_choice", "A")
        for amount in (1, 2, 2, 2):
            self.assertTrue(self.game.counting.submit(amount))
            self.story.chapter3.update_counting(10, roll=lambda lo, hi: 2)
        self.drain_dialogues()
        self.choose("scene_19_choice", route)
        self.assertEqual(self.game.chapter4_route, route)
        self.assertTrue(self.game.has_event("chapter_3_completed"))
        checkpoint = save_manager.get_save_slot_info(1)
        if self.settings.autosave_enabled:
            self.assertEqual(checkpoint["status"], "DATA")
            self.assertTrue(save_manager.get_save_slot_info(1)["exists"])
            self.assertEqual(self.advance.__globals__["save_controller"].last_autosave_result.checkpoint_id, "AS-08")
        else:
            self.assertEqual(checkpoint["status"], "NO DATA")
            self.assertFalse(checkpoint["exists"])
        self.drain_dialogues()

    def assert_ending(self, scene, ending):
        self.assertFalse(self.game.chapter3_trial)
        self.assertEqual((self.game.current_scene, self.game.game_state), (scene, SUCCESS))
        self.assertEqual(self.archive.unlocked(), {ending})

    def test_r01_tomorrow(self):
        self.reach_chapter4("A")
        for door in ("T-3", "T+0", "T+7"):
            self.assertTrue(self.chapter.open_memory(door))
            self.drain_dialogues()
        self.assertTrue(self.chapter.continue_memories())
        self.drain_dialogues()
        for _ in range(3):
            self.assertEqual(traverse(self.game.parkour), "complete")
            self.assertTrue(self.chapter.finish_parkour_section())
            self.drain_dialogues()
        self.assert_ending(COMPLETE, "tomorrow")

    def test_r02_first_day(self):
        self.reach_chapter4("B")
        for obj in ACTIVITIES:
            self.f.open(obj)
            self.drain_dialogues()
        for action in ("wax", "wait", "wood", "wait", *EMBLEMS):
            self.assertTrue(self.chapter.board_action(action))
            self.drain_dialogues()
        self.assert_ending(B_COMPLETE, "first_day")

    def reach_crossroads(self):
        self.reach_chapter4("C")
        for obj in INVESTIGATIONS:
            self.interact(obj, "back")
        self.f.open(PALM)
        self.drain_dialogues()
        for action in ("carve", "present", "rub", "future", "reply"):
            self.assertTrue(self.chapter.time_link_action(action))
        self.drain_dialogues()
        for beat in (1, 4, 6):
            self.assertTrue(self.chapter.timing_action(("send", beat)))
            self.assertFalse(self.chapter.timing_action("transfer"))
            self.chapter.update_timing(1.04)
        self.drain_dialogues()
        self.assertTrue(self.chapter.timing_action("transfer"))
        self.drain_dialogues()
        self.assertTrue(self.chapter.time_link_action("receive"))
        self.drain_dialogues()

    def complete_echo(self):
        self.interact("c4_echo_door", "enter")
        self.drain_dialogues()
        for target, action in (
            ("e2_past", "travel"), ("e2_frame", "triangle"), ("e2_exit_past", "travel"),
            ("e2_now", "travel"), ("e2_paper", "operate"), ("e2_exit_now", "travel"),
            ("e2_future", "travel"), ("e2_page", "operate"), ("e2_exit_future", "travel"),
            ("e2_anchor", "0346"), ("e3_ward_machine", "travel"), ("e3_valve", "operate"),
            ("e3_machine_ward", "travel"), ("e3_monitor", "operate"), ("e3_ward_hall", "travel"),
            ("e3_gate", "97"), ("e4_clock", "operate"), ("e4_chute", "operate"), ("e4_home", "operate"),
        ):
            self.assertTrue(self.f.interaction.open_object(target), target)
            # 錨點以正式鍵盤事件輸入四位讀數
            if target == "e2_anchor":
                self.f.click("anchor_input_box")
                for digit in action:
                    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.key.key_code(digit), unicode=digit)
                    self.f.interaction.handle_key(event)
                self.f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
            elif target == "e3_gate":
                for index, digit in enumerate(action):
                    for _ in range(int(digit)):
                        self.f.click((index, 1))
                self.f.click("submit")
            else:
                self.f.click(action)
            self.drain_dialogues()
            if self.f.ui.mode == "item_notification":
                self.f.click("ok")
            if self.f.ui.is_open():
                self.f.click("back")
        self.assertTrue(self.game.echo_branch.completed)

    def finish_coordinate(self, code, *, echo=False, back=False):
        self.reach_crossroads()
        final = self.chapter.final
        if back:
            self.interact("c_terminal", "continue")
            self.drain_dialogues()
            self.assertTrue(final.coordinate_action((0, 1)))
            self.assertEqual(final.coordinate_action("back"), "chapter4_coordinate_return")
        if echo:
            self.complete_echo()
        else:
            self.assertIsNone(self.game.echo_branch)
        self.interact("c_terminal", "continue")
        self.drain_dialogues()
        if back:
            self.assertEqual(self.game.world_coordinates.coordinate, "199")
        for index, digit in enumerate(code):
            current = int(self.game.world_coordinates.coordinate[index])
            for _ in range((int(digit) - current) % 10):
                self.assertTrue(final.coordinate_action((index, 1)))
        self.assertTrue(final.coordinate_action("submit"))
        self.drain_dialogues()
        if code == "101":
            self.assert_ending(C_COMPLETE, "one_hundred_one")
            return
        for target in ("d_diary", "d_mirror", "d_clock"):
            self.interact(target, "back")
        self.interact("d_photo", "flip")
        self.drain_dialogues()
        self.f.click("ok")
        self.interact("d_door", "operate")
        self.drain_dialogues()
        self.assertTrue(final.update_silence(3))
        self.drain_dialogues()
        self.assert_ending(D_COMPLETE, "world_zero")

    def test_r03_skip_echo_101(self):
        self.finish_coordinate("101")

    def test_r04_complete_echo_101(self):
        self.finish_coordinate("101", echo=True)

    def test_r05_skip_echo_000(self):
        self.finish_coordinate("000")

    def test_r06_complete_echo_000(self):
        self.finish_coordinate("000", echo=True)

    def test_r07_return_and_restore_coordinate(self):
        self.finish_coordinate("101", echo=True, back=True)
