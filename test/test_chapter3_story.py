import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DeveloperController
from game_states import CHOICE, DIALOGUE, SPACE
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
        self.assertTrue(self.dev.apply_preset("chapter3_d3_ready"))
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
        self.assertEqual(self.f.ui.current_object_id, "d_palm")
        self.click("present")
        self.assertTrue(self.game.has_item("d_palm"))
        self.assertEqual(self.f.dialogue.lines[2]["text"], "男人的輪廓閃了一下。")
        self.f.finish()
        self.assertEqual(self.game.current_scene, "scene_18")
        self.assertEqual(self.game.game_state, DIALOGUE)

    def test_missing_photo_does_not_advance_or_grant_item(self):
        self.assertTrue(self.dev.apply_preset("chapter3_photo"))
        self.game.remove_item("photo_1")
        self.f.interaction.sync_chapter3_evidence()
        self.assertEqual(self.f.ui.draw(self.screen, (-1, -1)), {})
        self.assertFalse(self.story.chapter3.present_evidence("photo_1"))
        self.assertFalse(self.game.has_item("photo_1"))

    def test_choice_art_branch_handoffs_and_retry_keep_permanent_endings(self):
        self.assertTrue(self.dev.apply_preset("chapter3_choices"))
        self.assertEqual(self.game.game_state, CHOICE)
        buttons = self.f.game_ui.draw_chapter3_choices(self.screen, (-1, -1), self.story.choice_controller)
        self.assertEqual([opt["text"] for _, opt in buttons], ["走到床邊", "告訴她真相", "轉身離開"])
        self.assertTrue(all(self.f.game_ui.load_image(opt["asset"]) is not None for _, opt in buttons))
        for key, pending in (("A", "chapter_3_count_pending"), ("B", "chapter_3_count_pending"),
                             ("C", "chapter_3_bad_end_pending")):
            self.assertTrue(self.story.chapter3.select_branch(key))
            self.assertFalse(self.story.chapter3.select_branch(key))
            self.f.finish()
            self.assertEqual(self.game.current_scene, pending)
            self.assertEqual(self.game.chapter, 2)
            self.game.add_item("later_item")
            self.game.complete_event("ending_5_unlocked")
            self.assertTrue(self.story.chapter3.restore_retry())
            self.assertEqual(self.game.current_scene, "scene_18_choice")
            self.assertTrue(self.game.chapter3_trial)
            self.assertTrue(self.game.has_item("photo_1"))
            self.assertTrue(self.game.has_item("d_palm"))
            self.assertFalse(self.game.has_item("later_item"))
            self.assertTrue(self.game.has_event("ending_5_unlocked"))

    def test_flicker_uses_copied_sprite(self):
        self.assertTrue(self.dev.apply_preset("chapter3_flicker"))
        self.assertEqual(self.f.dialogue.current_index, 2)
        ui = self.f.game_ui
        image = ui.load_image("assets/素材庫/角色/main_character.png")
        original = pygame.image.tobytes(image, "RGBA")
        alpha = image.get_alpha()
        ui.draw_chapter3_cinematic(self.screen, "scene_17_truth", 0)
        bright = pygame.image.tobytes(self.screen, "RGB")
        ui.draw_chapter3_cinematic(self.screen, "scene_17_truth", .12)
        self.assertNotEqual(pygame.image.tobytes(self.screen, "RGB"), bright)
        self.assertEqual(pygame.image.tobytes(image, "RGBA"), original)
        self.assertEqual(image.get_alpha(), alpha)

    def test_save_choice_checkpoint_in_temporary_slot(self):
        self.assertTrue(self.dev.apply_preset("chapter3_choices"))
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
            self.assertEqual(clone.current_scene, "chapter_3_count_pending")
            self.assertTrue(clone.chapter3_mechanisms.powered)
            self.assertEqual(clone.chapter3_retry, self.game.chapter3_retry)

    def test_restore_pending_evidence_reopens_required_panel_from_front(self):
        self.assertTrue(self.dev.apply_preset("chapter3_palm"))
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
            self.assertTrue(self.dev.apply_preset("chapter3_" + key))
            self.assertEqual(self.game.current_scene, scene)
            self.assertTrue(self.game.has_item("photo_1"))
            self.assertTrue(self.game.has_item("d_palm"))
            self.assertTrue(self.game.has_event("d_white_door_opened"))
            self.assertTrue(self.game.chapter3_trial)
            self.assertEqual(self.game.chapter, 2)
