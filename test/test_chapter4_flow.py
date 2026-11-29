import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from game_states import DIALOGUE, MEMORY_DOORS
from managers import save_manager
from managers.chapter4_story import DOORS, INTRO, LINK, RUN_PENDING
from managers.game_manager import GameManager
from test import test_chapter2_flow as flow

pygame = flow.pygame


class Chapter4FlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((640, 480))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.story = self.f.story
        self.game = self.f.game
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)

    def start(self):
        self.assertTrue(self.dev.apply_preset("chapter4_a_intro"))

    def test_intro_routes_and_preserved_chapter_progress(self):
        for route in "BC":
            flow.prepare_developer_fixture(self.dev, "chapter3_end_" + route.lower())
            self.assertTrue(self.story.chapter3.continue_to_chapter4())
            self.assertEqual(self.game.current_scene, f"chapter_4_{route.lower()}_pending")
        flow.prepare_developer_fixture(self.dev, "chapter3_end_a")
        self.game.complete_event("chapter_1_completed")
        self.game.learn_knowledge("existing_knowledge")
        self.assertTrue(self.story.chapter3.continue_to_chapter4())
        self.assertEqual((self.game.current_scene, self.game.game_state), (INTRO, DIALOGUE))
        self.assertIsNone(self.game.current_space)
        for key in ("chapter_1_completed", "chapter_2_completed", "chapter_3_completed"):
            self.assertTrue(self.game.has_event(key))
        self.assertTrue(self.game.has_item("photo_1"))
        self.assertTrue(self.game.has_item("d_palm"))
        self.assertTrue(self.game.has_knowledge("existing_knowledge"))
        self.assertTrue(self.game.collapse.paused)
        self.assertIsNone(self.game.counting)
        self.assertFalse(self.story.chapter4.start_route_a())
        self.f.finish()
        self.assertEqual((self.game.current_scene, self.game.game_state), (DOORS, MEMORY_DOORS))
        self.assertEqual(self.game.chapter, 3)

    def test_story_finishes_each_memory_and_waits_for_manual_continue(self):
        self.start()
        self.f.finish()
        ui = self.f.game_ui
        doors = self.game.memory_doors
        buttons = lambda: ui.draw_memory_doors(self.screen, (-1, -1), doors, self.game.current_scene)
        self.assertEqual(set(buttons()), {"T-3", "T+0", "T+7"})
        for key in ("T+7", "T-3", "T+0"):
            self.assertTrue(self.story.chapter4.open_memory(key))
            self.assertFalse(doors.is_viewed(key))
            self.assertFalse(self.story.chapter4.continue_memories())
            self.f.finish()
            self.assertEqual(self.game.current_scene, DOORS)
            self.assertTrue(doors.is_viewed(key))
        self.assertIn("continue", buttons())
        self.assertTrue(self.story.chapter4.open_memory("T+7"))
        self.f.finish()
        self.assertTrue(self.story.chapter4.continue_memories())
        self.assertFalse(self.story.chapter4.continue_memories())
        self.assertEqual(self.game.current_scene, LINK)
        self.assertTrue(any("夾層" in line["text"] and "空白" in line["text"] for line in self.f.dialogue.lines))
        self.f.finish()
        self.assertEqual(self.game.current_scene, RUN_PENDING)
        self.assertEqual(set(buttons()), {"menu"})
        self.assertTrue(doors.link_completed)
        self.assertEqual(self.game.chapter, 3)

    def test_memory_door_hitboxes_follow_the_fitted_background(self):
        from managers.memory_doors import MemoryDoors

        ui = self.f.game_ui
        for size in ((640, 480), (800, 600), (1200, 900)):
            with self.subTest(size=size):
                screen = pygame.Surface(size)
                buttons = ui.draw_memory_doors(screen, (-1, -1), MemoryDoors(), DOORS)
                inset = (size[1] - round(size[0] * 720 / 1280)) // 2
                for key, x in (("T-3", 312), ("T+0", 641), ("T+7", 971)):
                    rect = buttons[key]
                    self.assertTrue(rect.collidepoint(round(x * size[0] / 1280),
                                                      inset + round(235 * size[0] / 1280)))
                    self.assertFalse(rect.collidepoint(round(x * size[0] / 1280),
                                                       inset + round(400 * size[0] / 1280)))
                self.assertEqual(set(buttons), {"T-3", "T+0", "T+7"})

    def test_gm_and_f8_checkpoints_are_consistent(self):
        from ui.developer_ui import DeveloperUI

        self.dev.open()
        self.dev.select_category("Chapter 4")
        gm = self.f.game_ui.draw_gm_skip_screen(self.screen, (-1, -1), selected_chapter=4)
        f8 = DeveloperUI(self.f.game_ui).draw(self.screen, (-1, -1), self.dev, self.game, False)
        keys = [key for key, _ in DEV_PRESETS["Chapter 4"]]
        self.assertEqual(len(keys), 10)
        self.assertEqual([key for rect, key in gm["stages"]], keys)
        self.assertEqual([key for key in f8 if key.startswith("chapter4_")], keys)
        for rect, _ in gm["stages"]:
            self.assertLessEqual(rect.bottom, gm["back"].top)
        for key in keys:
            self.assertTrue(self.dev.apply_preset(key, gm=True))
            self.assertTrue(self.game.chapter3_trial)
            self.assertEqual(self.game.chapter4_route, "A")
            for event in ("chapter_1_completed", "chapter_2_completed", "chapter_3_completed"):
                self.assertTrue(self.game.has_event(event))
            self.assertTrue(self.game.has_item("photo_1"))

    def test_memories_and_story_states_round_trip_in_temporary_slot(self):
        from controllers.save_controller import SaveController

        tmp = Path(gettempdir()) / f"i2p-memories-{uuid4().hex}"
        tmp.mkdir()
        self.addCleanup(tmp.rmdir)
        self.addCleanup((tmp / "slot_1.json").unlink, missing_ok=True)
        with patch.object(save_manager, "SAVE_DIR", tmp):
            for key, _ in DEV_PRESETS["Chapter 4"]:
                with self.subTest(key=key):
                    self.assertTrue(self.dev.apply_preset(key))
                    controller = SaveController(game=self.game, player=None, hotbar_controller=None,
                                                dialogue_controller=self.f.dialogue, story_manager=self.story)
                    if self.game.game_state == DIALOGUE:
                        self.f.dialogue.visible_characters = len(self.f.dialogue.lines[0]["text"])
                    controller._save(1, (640, 480), None, screenshot=None)
                    clone, session = GameManager(), {}
                    self.assertTrue(save_manager.load_game(clone, 1, restored_session=session))
                    f = flow.Chapter2FlowTests()
                    f.screen = self.screen
                    f.setUp()
                    f.build(clone)
                    self.assertTrue(f.story.chapter4.restore(session.get("dialogue")))
                    self.assertEqual(clone.memory_doors.to_dict(), self.game.memory_doors.to_dict())
                    self.assertEqual((clone.current_scene, clone.game_state), (self.game.current_scene, self.game.game_state))
                    if self.game.game_state == DIALOGUE:
                        self.assertEqual(f.dialogue.visible_characters, self.f.dialogue.visible_characters)

    def test_legacy_a_pending_restarts_intro(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_end_a")
        self.game.current_scene = "chapter_4_a_pending"
        self.assertTrue(self.story.chapter4.restore(None))
        self.assertEqual(self.game.current_scene, INTRO)
        self.assertEqual(self.game.memory_doors.viewed_memories, set())
