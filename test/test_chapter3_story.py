import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DeveloperController
from game_states import CHOICE, COUNTING, DIALOGUE, SPACE
from managers import save_manager
from managers.game_manager import GameManager
from test import test_chapter2_flow as flow
from ui.dialogue_ui import ChoiceController

pygame = flow.pygame


class Chapter3StoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.game = self.f.game
        self.story = self.f.story
        self.story.choice_controller = ChoiceController()
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)

    def click(self, action):
        buttons = self.f.ui.draw(self.screen, (-1, -1))
        self.f.interaction.handle_click(buttons, buttons[action].center)

    def test_manual_white_door_then_both_mandatory_evidence_panels(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_d3_ready")
        self.game.add_item("photo_1")
        self.assertFalse(self.story.chapter3.start_front_room())
        self.f.interaction.open_object("d_white_door")
        self.click("operate")
        self.assertEqual((self.game.current_scene, self.game.current_space, self.game.game_state),
                         ("scene_17", None, DIALOGUE))
        self.assertTrue(self.game.collapse.paused)
        self.assertFalse(self.story.chapter3.start_front_room())
        self.assertEqual(len(self.f.dialogue.lines), 6)
        self.assertEqual(self.f.dialogue.lines[-1]["text"], "那張照片，是我的。")
        self.f.finish()
        self.assertEqual(self.f.ui.current_object_id, "photo_1")
        self.assertEqual(self.f.ui.photo_side, "front")
        self.assertFalse(self.story.chapter3.present_evidence("d_palm"))
        for key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=key))
            self.assertEqual(self.game.current_scene, "scene_17_evidence_photo")
        self.click("present")
        self.assertEqual(self.game.current_scene, "scene_17_photo")
        self.assertTrue(self.game.has_item("photo_1"))
        self.assertFalse(self.story.chapter3.present_evidence("photo_1"))
        self.f.finish()
        self.assertEqual(self.f.ui.current_object_id, "palm_evidence")
        self.click("present")
        self.assertTrue(self.game.has_event("palm_evidence"))
        self.assertFalse(self.game.has_item("d_palm"))
        self.assertEqual(self.f.dialogue.lines[2]["text"], "男人的輪廓閃了一下。")
        self.f.finish()
        self.assertEqual(self.game.current_scene, "scene_18")
        self.assertEqual(self.game.game_state, DIALOGUE)

    def test_missing_photo_does_not_advance_or_grant_item(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_photo")
        self.game.remove_item("photo_1")
        self.f.interaction.sync_chapter3_evidence()
        self.assertEqual(self.f.ui.draw(self.screen, (-1, -1)), {})
        self.assertFalse(self.story.chapter3.present_evidence("photo_1"))
        self.assertFalse(self.game.has_item("photo_1"))

    def test_choice_art_branch_handoffs_and_retry_keep_permanent_endings(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_choices")
        self.assertEqual(self.game.game_state, CHOICE)
        buttons = self.f.game_ui.draw_chapter3_choices(self.screen, (-1, -1), self.story.choice_controller)
        self.assertEqual([opt["text"] for _, opt in buttons], ["走到床邊", "告訴她真相", "轉身離開"])
        self.assertTrue(all(self.f.game_ui.load_image(opt["asset"]) is not None for _, opt in buttons))
        for key, pending in (("A", "chapter_3_count"), ("B", "chapter_3_count"),
                             ("C", "chapter_3_bad_end_pending")):
            self.assertTrue(self.story.chapter3.select_branch(key))
            self.assertFalse(self.story.chapter3.select_branch(key))
            self.f.read_current_dialogue()
            self.assertEqual(self.game.current_scene, pending)
            if key != "C":
                self.assertEqual(self.game.game_state, COUNTING)
                self.assertEqual((self.game.counting.number, self.game.counting.phase), (85, "waiting"))
            else:
                self.assertIsNone(self.game.counting)
            self.assertEqual(self.game.chapter, 2)
            self.game.add_item("later_item")
            self.game.complete_event("ending_5_unlocked")
            self.assertTrue(self.story.chapter3.restore_retry())
            self.assertEqual(self.game.current_scene, "scene_18_choice")
            self.assertTrue(self.game.chapter3_trial)
            self.assertTrue(self.game.has_item("photo_1"))
            self.assertTrue(self.game.has_event("palm_evidence"))
            self.assertFalse(self.game.has_item("d_palm"))
            self.assertFalse(self.game.has_item("later_item"))
            self.assertTrue(self.game.has_event("ending_5_unlocked"))

    def test_flicker_dims_front_room_and_restores_original_brightness(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_flicker")
        self.assertEqual(self.f.dialogue.current_index, 2)
        ui = self.f.game_ui
        image = ui.load_image("assets/素材庫/第三章/過場動畫/Scene17_網站前室.jpg")
        original = pygame.image.tobytes(image, "RGBA")
        alpha = image.get_alpha()
        ui.draw_chapter3_cinematic(self.screen, "scene_17_truth")
        bright = pygame.image.tobytes(self.screen, "RGB")
        for elapsed in (0, .24, 1.2, 2):
            with self.subTest(elapsed=elapsed):
                ui.draw_chapter3_cinematic(self.screen, "scene_17_truth", elapsed)
                self.assertEqual(pygame.image.tobytes(self.screen, "RGB"), bright)
        ui.draw_chapter3_cinematic(self.screen, "scene_17_truth", .12)
        self.assertNotEqual(pygame.image.tobytes(self.screen, "RGB"), bright)
        self.assertEqual(pygame.image.tobytes(image, "RGBA"), original)
        self.assertEqual(image.get_alpha(), alpha)

    def test_save_choice_checkpoint_in_temporary_slot(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_choices")
        self.game.chapter3_trial = False
        self.game.chapter3_retry["gm_trial"] = False
        temp = Path(gettempdir()) / f"i2p-story-{uuid4().hex}"
        temp.mkdir()
        self.addCleanup(temp.rmdir)
        self.addCleanup((temp / "slot_1.json").unlink, missing_ok=True)
        with patch.object(save_manager, "SAVE_DIR", temp):
            self.story.chapter3.select_branch("B")
            self.f.finish()
            save_manager.save_game(self.game, 1)
            clone = GameManager()
            self.assertTrue(save_manager.load_game(clone, 1))
            self.assertEqual(clone.current_scene, "chapter_3_count")
            self.assertTrue(clone.chapter3_mechanisms.powered)
            self.assertEqual(clone.chapter3_retry, self.game.chapter3_retry)

    def test_restore_pending_evidence_reopens_required_panel_from_front(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_palm")
        state = {
            "game": self.game, "game_ui": self.f.game_ui, "story_manager": self.story,
            "interaction_controller": self.f.interaction, "dialogue_controller": self.f.dialogue,
            "reset_gameplay_ui": self.f.ui.close, "scale_player_for_window": Mock(),
            "screen": self.screen, "DIALOGUE": DIALOGUE, "SPACE": SPACE, "CHOICE": CHOICE,
            "UI_GAME": "game",
        }
        restore = flow.home_function("restore_loaded_session", state)
        restore({"has_player_position": False})
        self.assertEqual(self.game.current_scene, "scene_17_evidence_palm")
        self.assertEqual(self.f.ui.mode, "story_evidence")
        self.assertFalse(self.story.chapter3.present_evidence("photo_1"))
        self.click("present")
        self.assertEqual(self.game.current_scene, "scene_17_truth")

    def test_gm_presets_build_evidence_and_branch_progress(self):
        expected = {"scene17": "scene_17", "photo": "scene_17_evidence_photo",
                    "palm": "scene_17_evidence_palm", "flicker": "scene_17_truth",
                    "scene18": "scene_18", "choices": "scene_18_choice",
                    "a": "scene_18_a", "b": "scene_18_b", "c": "scene_18_c"}
        for key, scene in expected.items():
            flow.prepare_developer_fixture(self.dev, "chapter3_" + key)
            self.assertEqual(self.game.current_scene, scene)
            self.assertTrue(self.game.has_item("photo_1"))
            self.assertTrue(self.game.has_event("palm_evidence"))
            self.assertFalse(self.game.has_item("d_palm"))
            self.assertTrue(self.game.has_event("d_white_door_opened"))
            self.assertTrue(self.game.chapter3_trial)
            self.assertEqual(self.game.chapter, 2)

    def test_all_scene19_routes_and_chapter_end_save(self):
        temp = Path(gettempdir()) / f"i2p-count-{uuid4().hex}"
        temp.mkdir()
        self.addCleanup(temp.rmdir)
        self.addCleanup((temp / "slot_1.json").unlink, missing_ok=True)
        with patch.object(save_manager, "SAVE_DIR", temp):
            for route in "ABC":
                flow.prepare_developer_fixture(self.dev, "chapter3_final_choice")
                self.assertEqual((self.game.counting.number, self.game.collapse.remaining), (99, 1))
                buttons = self.f.game_ui.draw_chapter3_choices(self.screen, (-1, -1), self.story.choice_controller)
                self.assertEqual([option["id"] for _, option in buttons], list("ABC"))
                self.assertTrue(all(self.f.game_ui.load_image(option["asset"]) is not None for _, option in buttons))
                self.assertTrue(self.story.chapter3.select_final_branch(route))
                self.assertFalse(self.story.chapter3.select_final_branch(route))
                self.assertEqual(self.game.chapter, 2)
                self.f.finish()
                self.assertEqual((self.game.current_scene, self.game.chapter4_route, self.game.chapter),
                                 (f"scene_20_{route.lower()}", route, 3))
                self.assertTrue(self.game.has_event("chapter_3_completed"))
                self.assertFalse(self.game.has_event("ending_5_unlocked"))
                save_manager.save_game(self.game, 1)
                restored = GameManager()
                self.assertTrue(save_manager.load_game(restored, 1))
                self.assertEqual((restored.current_scene, restored.chapter4_route), (f"scene_20_{route.lower()}", route))
                self.assertFalse(self.story.chapter3.continue_to_chapter4())
                entry_scenes = {"A": "scene_20_a", "B": "scene_20_b", "C": "scene_20_c"}
                self.assertEqual(self.game.current_scene, entry_scenes[route])

    def test_counting_checkpoints_and_failed_retry(self):
        states = {
            "count_start": (85, "waiting"), "count_wait": (90, "waiting"),
            "count_nian": (86, "nian"), "count_near": (99, "waiting"),
            "count_failed": (100, "failed"),
        }
        for name, expected in states.items():
            flow.prepare_developer_fixture(self.dev, "chapter3_" + name)
            self.assertEqual((self.game.counting.number, self.game.counting.phase), expected)
            self.assertEqual(self.game.game_state, COUNTING)
            self.assertTrue(self.game.chapter3_retry["gm_trial"])
            self.assertTrue(self.game.has_event("d_white_door_opened"))
        self.assertFalse(self.game.has_event("chapter_3_completed"))
        self.assertTrue(self.story.chapter3.restore_retry())
        self.assertIsNone(self.game.counting)
        self.assertTrue(self.game.has_item("photo_1"))
        self.assertTrue(self.game.has_event("palm_evidence"))
        self.assertFalse(self.game.has_item("d_palm"))

    def test_legacy_count_pending_load_enters_playable_game_at_85(self):
        flow.prepare_developer_fixture(self.dev, "chapter3_choices")
        self.story.chapter3.set_node("chapter_3_count_pending")
        state = {
            "game": self.game, "game_ui": self.f.game_ui, "story_manager": self.story,
            "interaction_controller": self.f.interaction, "dialogue_controller": self.f.dialogue,
            "reset_gameplay_ui": self.f.ui.close, "scale_player_for_window": Mock(),
            "screen": self.screen, "DIALOGUE": DIALOGUE, "SPACE": SPACE, "CHOICE": CHOICE,
            "UI_GAME": "game",
        }
        flow.home_function("restore_loaded_session", state)({"has_player_position": False})
        self.assertEqual(self.game.game_state, COUNTING)
        self.assertEqual((self.game.counting.number, self.game.counting.phase), (85, "waiting"))
        self.assertTrue(self.game.has_event("palm_evidence"))
        self.assertFalse(self.game.has_item("d_palm"))
