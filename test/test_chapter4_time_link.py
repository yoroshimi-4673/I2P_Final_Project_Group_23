import json
import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DeveloperController
from controllers.save_controller import SaveController
from controllers.settings_controller import SettingsController
from game_states import DIALOGUE, SUCCESS, TIME_LINK
from managers import save_manager
from story.chapter4_story import C_TIME_LINK, C_TIME_PENDING, C_TIME_REPLY, C_TIMING_INTRO
from managers.game_manager import GameManager
from mechanisms.chapter4.time_link import TimeLink
from test import test_chapter2_flow as flow
from ui.dialogue_ui import wrap_text
from ui.time_link_ui import PROJECTIONS, TimeLinkUI


pygame = flow.pygame


class Chapter4TimeLinkTests(unittest.TestCase):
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
        self.game, self.story = self.f.game, self.f.story
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)
        self.ui = TimeLinkUI(self.f.game_ui)

    def test_formal_entry_reply_and_overlay_input(self):
        self.dev.apply_preset("chapter4_c_lab")
        chapter = self.story.chapter4
        self.assertFalse(chapter._enter_time_link())
        self.dev.apply_preset("chapter4_c_merge")
        self.assertFalse(chapter._enter_time_link())  # 合併劇情尚未播完
        self.game.chapter4_route = "B"
        self.assertFalse(chapter._enter_time_link())
        self.game.chapter4_route = "C"
        self.game.chapter3_trial = False
        self.story.finish_dialogue_action()

        self.assertEqual((self.game.current_scene, self.game.game_state), (C_TIME_LINK, TIME_LINK))
        progress = (self.game.inventory[:], self.game.story_events[:], self.game.inspected_objects[:],
                    self.game.discovered_items[:], self.game.solved_puzzles[:])
        env = {"game": self.game, "story_manager": self.story, "TIME_LINK": TIME_LINK,
               "ui_screen": "game", "UI_GAME": "game", "ui_overlay": "settings"}
        click = flow.home_function("handle_time_link_click", env)
        buttons = self.ui.draw(self.screen, (-1, -1), self.game)
        position = buttons["carve"].center
        self.assertFalse(click(buttons, position))
        env["ui_overlay"] = "save"
        self.assertFalse(click(buttons, position))
        env["ui_overlay"] = None
        self.assertTrue(click(buttons, position))
        self.assertFalse(click(buttons, position))
        for era, action in (("present", "rub"), ("future", "reply")):
            self.assertTrue(chapter.time_link_action(era))
            buttons = self.ui.draw(self.screen, (-1, -1), self.game)
            self.assertTrue(click(buttons, buttons[action].center))
        self.assertEqual((self.game.current_scene, self.game.game_state), (C_TIME_REPLY, DIALOGUE))
        self.assertFalse(click(buttons, buttons["reply"].center))
        self.assertFalse(self.game.time_link.received)
        self.assertIsNone(self.game.current_space)
        ending_manager = Mock()
        finish = flow.home_function("finish_dialogue_and_open_ready_puzzle", {
            "game": self.game, "story_manager": self.story, "interaction_controller": self.f.interaction,
            "gm_trial_mode": False, "ending_manager": ending_manager, "SPACE": "space",
        })
        finish()
        self.assertEqual((self.game.current_scene, self.game.game_state), (C_TIMING_INTRO, DIALOGUE))
        self.assertEqual(self.game.chapter, 3)
        self.assertEqual(progress, (self.game.inventory, self.game.story_events, self.game.inspected_objects,
                                    self.game.discovered_items, self.game.solved_puzzles))
        ending_manager.unlock.assert_not_called()

    def test_projection_mark_and_settings_bounds(self):
        ui = self.f.game_ui
        settings = SettingsController()
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            screen = pygame.Surface(size)
            for preset, era, action in (
                ("time", "present", None), ("time", "future", None), ("time", "past", "carve"),
                ("carved", "past", None), ("carved", "present", "rub"),
                ("rubbed", "present", None), ("rubbed", "future", "reply"),
            ):
                with self.subTest(size=size, era=era):
                    self.dev.apply_preset(f"chapter4_c_{preset}")
                    self.story.chapter4.time_link_action(era)
                    buttons = self.ui.draw(screen, (-1, -1), self.game)
                    expected = set(PROJECTIONS)
                    if action:
                        expected.add(action)
                    self.assertEqual(set(buttons), expected)
                    self.assertTrue(all(screen.get_rect().contains(rect) for rect in buttons.values()))
                    self.assertTrue(all(not rect.colliderect(ui.get_settings_button_rect(screen))
                                        for rect in buttons.values()))
                    caption = pygame.Rect(0, 0, round(710 * size[0] / 800), round(74 * size[1] / 600))
                    lines = wrap_text(self.ui.caption(self.game.time_link), ui.font_ui, caption.width)
                    self.assertLessEqual(len(lines) * ui.font_ui.get_linesize(), caption.height)

            fitting = pygame.Rect(44, 60, size[0] // 4, size[1] // 3)
            image = ui.load_image(PROJECTIONS["future"][3])
            fitted = ui.get_fitted_image_rect(image, fitting)
            self.assertLessEqual(abs(fitted.width / fitted.height - image.get_width() / image.get_height()), .02)
            anchor = PROJECTIONS["future"][4]
            self.ui.draw_marks(screen, fitted, anchor, dotted=True)
            x = fitted.x + round(fitted.width * anchor[0])
            y = fitted.y + round(fitted.height * anchor[1])
            radius = max(4, round(min(fitted.size) * .05))
            for dx, dy in ((0, -radius), (radius * 2, radius // 2), (radius * 3, radius // 2)):
                self.assertEqual(screen.get_at((x + dx, y + dy))[:3], (70, 39, 23))

            buttons = ui.draw_settings_overlay(screen, (-1, -1), 50, allow_load=True)
            self.assertEqual(settings.handle_click(buttons, buttons["save"].center), "open_save")
            self.assertEqual(settings.handle_click(buttons, buttons["load"].center), "open_load")
            trial = ui.draw_settings_overlay(screen, (-1, -1), 50, allow_save=False, trial_mode=True)
            self.assertNotIn("save", trial)

    def test_time_link_save_restore_and_old_pending(self):
        tmp = Path(gettempdir()) / f"i2p-time-link-{uuid4().hex}"
        tmp.mkdir()
        self.addCleanup(tmp.rmdir)
        self.addCleanup((tmp / "slot_1.json").unlink, missing_ok=True)
        with patch.object(save_manager, "SAVE_DIR", tmp):
            controller = SaveController(game=self.game, player=None, hotbar_controller=None,
                                        dialogue_controller=self.f.dialogue, story_manager=self.story)
            for preset in ("time", "carved", "rubbed", "reply", "timing"):
                with self.subTest(preset=preset):
                    self.dev.apply_preset(f"chapter4_c_{'reply' if preset == 'timing' else preset}")
                    if preset == "timing":
                        self.story.finish_dialogue_action()
                    elif preset == "reply":
                        self.f.dialogue.current_index = 1
                    elif preset == "time":
                        self.story.chapter4.time_link_action("future")
                    controller.open_ingame(None)
                    controller.execute_action(("save", 1), screen_size=(800, 600))
                    self.assertEqual(controller.mode, "saved")
                    self.assertEqual(controller.activate("yes"), ("game", None))
                    saved_scene, saved_link = self.game.current_scene, self.game.time_link
                    session = {}
                    self.assertTrue(save_manager.load_game(self.game, 1, restored_session=session))
                    self.assertFalse(self.game.chapter3_trial)
                    self.assertTrue(self.story.chapter4.restore(session.get("dialogue")))
                    self.assertEqual((self.game.current_scene, self.game.time_link), (saved_scene, saved_link))
                    if preset == "reply":
                        self.assertEqual(self.f.dialogue.current_index, 1)
            self.dev.apply_preset("chapter4_c_merge")
            self.game.current_scene, self.game.game_state = C_TIME_PENDING, SUCCESS
            save_manager.save_game(self.game, 1)
            self.assertTrue(save_manager.load_game(self.game, 1))
            self.assertIsNone(self.game.time_link)
            self.assertTrue(self.story.chapter4.restore(None))
            self.assertEqual((self.game.current_scene, self.game.time_link), (C_TIME_LINK, TimeLink()))
            save_manager.save_game(self.game, 1)
            path = tmp / "slot_1.json"
            saved = json.loads(path.read_text(encoding="utf-8"))
            saved["time_link"]["rubbed"] = True
            path.write_text(json.dumps(saved), encoding="utf-8")
            self.assertFalse(save_manager.load_game(GameManager(), 1))

    def test_new_game_clears_previous_trial_flags(self):
        self.dev.apply_preset("chapter4_c_time")
        state = {"gm_trial_mode": True, "game": self.game, "story_manager": self.story,
                 "reset_gameplay_ui": Mock(), "hotbar_controller": Mock(), "UI_GAME": "game",
                 "demo_ending": Mock()}
        flow.home_function("start_new_game", state)()
        self.assertEqual((state["ui_screen"], state["ui_overlay"]), ("game", None))
        self.assertFalse(state["gm_trial_mode"])
        self.assertFalse(self.game.chapter3_trial)
        self.assertIsNone(self.game.time_link)
