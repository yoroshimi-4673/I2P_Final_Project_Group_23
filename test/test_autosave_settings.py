import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import pygame

from controllers.developer_controller import DeveloperController
from controllers.save_controller import AutosaveResult, SaveController
from controllers.settings_controller import SettingsController
from game_states import GAME_OVER
from managers import save_manager as saves
from managers.game_manager import GameManager
from story.chapter4_story import LAB
from test import test_chapter2_flow as flow, test_egg_integration, test_save_slots
from test.test_parkour import traverse


SIZE = (800, 600)


class AutosaveTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        pygame.font.init()
        self.screen = pygame.display.set_mode(SIZE)
        files = test_save_slots.SaveSlotTests()
        files.setUp()
        self.addCleanup(files.doCleanups)
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(files.legacy.parent)))
        self.settings = SettingsController()
        path = self.settings.path
        path.parent.mkdir()
        self.addCleanup(path.parent.rmdir)
        self.addCleanup(path.unlink, missing_ok=True)
        f = self.f = flow.Chapter2FlowTests()
        f.screen = self.screen
        f.setUp()
        self.g, self.story = f.game, f.story
        self.formal = True
        self.c = SaveController(game=self.g, story_manager=self.story, dialogue_controller=f.dialogue,
                                settings=self.settings, formal_play=lambda: self.formal)
        self.c.active_save_slot = 2
        self.path = saves.get_save_path(2)

    def test_defaults_and_old_settings(self):
        self.assertFalse(self.settings.autosave_enabled)
        for value in ({}, {"volume": 38}, [], *({"autosave_enabled": v} for v in (1, 0, "true", None, [], {}))):
            self.settings.path.write_text(json.dumps(value))
            self.assertFalse(SettingsController().autosave_enabled)
        self.settings.path.write_text("{")
        with self.assertLogs(level="WARNING"):
            self.assertFalse(SettingsController().autosave_enabled)

    def test_persistence_and_write_failure(self):
        path = self.settings.path
        path.write_text('{"volume": 37, "muted": true, "future": [1]}')
        s = SettingsController()
        s.toggle_autosave()
        before = path.read_bytes()
        self.assertEqual(json.loads(before), dict(volume=37, muted=True, future=[1], autosave_enabled=True, language="zh-TW"))
        s = SettingsController()
        self.assertEqual((s.volume, s.last_volume, s.autosave_enabled), (0, 37, True))
        with patch.object(Path, "replace", side_effect=OSError), self.assertLogs(level="WARNING"):
            s.toggle_autosave()
        self.assertFalse(s.autosave_enabled)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(list(path.parent.iterdir()), [path])
        s.save_audio()
        self.assertFalse(SettingsController().autosave_enabled)

    def attempt(self, status, checkpoint="AS-04"):
        self.assertIs(self.c.autosave_active_slot(SIZE), status == "saved")
        self.assertEqual(self.c.last_autosave_result, AutosaveResult(status, checkpoint, self.c.active_save_slot))

    def test_guards(self):
        self.settings.toggle_autosave()
        for slot in (None, True, 0, 4, "1"):
            self.c.active_save_slot = slot
            self.story.start_scene_14()
            self.story.finish_chapter2()
            self.attempt("blocked")
        self.c.active_save_slot = 2
        for target, key, value in (
            (self, "formal", False), (self.g, "demo_mode", True), (self.g, "chapter3_trial", True),
            (self.g, "egg_save_locked", True), (self.g, "game_state", GAME_OVER),
            (self.story, "water", object()), (self.story, "water_pending", True),
            (self.g, "current_scene", "water_world_end"), (self.g, "current_space", "D2"),
        ):
            self.story.start_scene_14()
            self.story.finish_chapter2()
            with patch.object(target, key, value):
                self.attempt("blocked")
        self.assertFalse(saves.SAVE_DIR.exists())

    def test_attempt_lifetime_and_atomic_failure(self):
        self.story.start_scene_14()
        self.story.finish_chapter2()
        self.attempt("inactive")
        self.settings.toggle_autosave()
        self.attempt("duplicate")
        self.assertFalse(self.path.exists())
        self.story.start_scene_14()
        self.story.finish_chapter2()
        self.attempt("saved")
        before = self.path.read_bytes()
        self.story.finish_chapter2()
        self.attempt("duplicate")
        for target, method, error in ((Path, "replace", OSError), (saves, "_read_slot", ValueError)):
            self.story.start_scene_14()
            self.story.finish_chapter2()
            with patch.object(target, method, side_effect=error), self.assertLogs(level="WARNING"):
                self.attempt("failed")
            self.attempt("duplicate")
            self.assertEqual(self.path.read_bytes(), before)
        self.c.execute_action(("new", 3), start_new_game=self.story.start_new_game)
        self.assertTrue(self.settings.autosave_enabled)
        self.attempt("inactive", None)
        self.story.start_scene_14()
        self.story.finish_chapter2()
        self.attempt("saved")
        self.assertEqual(self.path.read_bytes(), before)
        self.c.execute_action(("menu", None))
        self.assertIsNone(self.c.active_save_slot)

    def test_manual_binding(self):
        c = self.c
        for i in (1, 2, 3):
            saves.save_game(self.g, i)
        old = [saves.get_save_path(i).read_bytes() for i in (1, 2, 3)]
        c.open_ingame(None)
        c.activate(3)
        c.back()
        self.assertEqual(c.active_save_slot, 2)
        c.selected_slot = 3
        with patch.object(Path, "replace", side_effect=OSError):
            c.execute_action(("save", 3), screen_size=SIZE)
        self.assertEqual(c.active_save_slot, 2)
        c.execute_action(("save", 3), screen_size=SIZE)
        self.assertEqual(c.active_save_slot, 3)
        self.settings.toggle_autosave()
        self.story.start_scene_14()
        self.story.finish_chapter2()
        self.attempt("saved")
        self.assertEqual([saves.get_save_path(i).read_bytes() for i in (1, 2)], old[:2])
        self.assertEqual(json.loads(saves.get_save_path(3).read_bytes())["current_scene"], "chapter_2_end")

    def check_event(self, checkpoint, enabled):
        self.attempt("saved" if enabled else "inactive", checkpoint)
        self.attempt("duplicate", checkpoint)
        if not enabled:
            self.assertFalse(self.path.exists())
            return
        raw = self.path.read_bytes()
        data = json.loads(raw)
        self.assertNotIn("autosave_enabled", data)
        self.assertNotIn("player_viewport_size", data["session"])
        self.assertTrue(all(value is None for value in data["player"].values()))
        restored, session = GameManager(), {}
        self.assertTrue(saves.load_game(restored, 2, restored_session=session))
        self.assertEqual(restored.current_scene, self.g.current_scene)
        self.assertEqual(restored.inventory, self.g.inventory)
        f = flow.Chapter2FlowTests()
        f.screen = self.screen
        f.setUp()
        f.build(restored)
        if checkpoint == "AS-04":
            f.story.start_chapter3()
            self.assertEqual(restored.current_scene, "scene_15")
        elif checkpoint == "AS-08":
            self.assertTrue(f.story.chapter3.continue_to_chapter4())
        else:
            self.assertTrue(f.story.chapter4.restore(session["dialogue"]))
            f.finish()
            self.assertEqual(restored.current_scene, LAB if checkpoint == "AS-A05" else "chapter_4_a_run")
        self.assertEqual(self.path.read_bytes(), raw)

    def test_five_checkpoints(self):
        dev = DeveloperController(self.g, self.story, self.f.interaction, enabled=True)
        for enabled in (False, True):
            self.settings.autosave_enabled = enabled
            self.story.start_new_game()
            self.story.start_scene_14()
            self.story.finish_chapter2()
            self.check_event("AS-04", enabled)
            self.g.current_scene = "scene_19_a"
            self.assertTrue(self.story.chapter3.finish_chapter("A"))
            self.check_event("AS-08", enabled)
            self.assertTrue(dev.apply_preset("chapter4_a_run"))
            self.g.chapter3_trial = False
            for checkpoint in ("AS-A03", "AS-A04", "AS-A05"):
                self.assertEqual(traverse(self.g.parkour), "complete")
                self.assertTrue(self.story.chapter4.finish_parkour_section())
                self.check_event(checkpoint, enabled)
                self.f.finish()

    def test_hint_and_hover(self):
        ui = self.f.game_ui
        hint = "開啟自動存檔後，將在特定章節事件自動存檔"
        for enabled, label in ((False, "自動存檔：關閉"), (True, "自動存檔：開啟")):
            for save, trial in ((False, False), (True, False), (False, True)):
                def draw(pos):
                    return ui.draw_settings_overlay(self.screen, pos, 50, save, trial, False, enabled)

                buttons = draw((-1, -1))
                rect = buttons["autosave"]
                with patch.object(ui, "draw_button", wraps=ui.draw_button) as button, \
                        patch.object(ui, "font_small", wraps=ui.font_small) as font:
                    draw(rect.center)
                    button.assert_any_call(self.screen, label, rect, True)
                    self.assertIn(hint, [call.args[0] for call in font.render.call_args_list])
                self.assertLessEqual(ui.font_small.size(hint)[0], 490 - 48)
                self.assertLess(ui.font_small.size(hint)[1], buttons["tutorial"].top - rect.bottom)
                self.assertIsNone(self.settings.handle_click(buttons, rect.midright))

    def test_route_without_autosave(self):
        from test.test_full_game_routes import FullGameRoutes

        route = FullGameRoutes()
        self.addCleanup(route.doCleanups)
        route.setUp()
        route.settings.autosave_enabled = False
        route.test_r01_tomorrow()
        self.assertFalse(saves.get_save_path(1).exists())

    def test_main_loop_toggle_load_and_trial(self):
        runner = test_egg_integration.MainLoopTests()
        self.addCleanup(runner.doCleanups)

        def frames(d):
            yield []
            settings = d["settings_controller"]
            runner.addCleanup(settings.path.unlink, missing_ok=True)
            c = d["save_controller"]
            yield runner.click(runner.last["menu_buttons"]["settings"])
            yield []
            yield runner.click(runner.last["settings_buttons"]["autosave"])
            yield []
            self.assertTrue(settings.autosave_enabled)
            self.assertEqual(d["ui_overlay"], "settings")
            yield runner.key(pygame.K_ESCAPE)
            d["handle_save_action"](("new", 1))
            yield []
            self.assertTrue(settings.autosave_enabled)
            d["game"].current_scene = "exploration"
            d["game"].enter_space("A")
            yield []
            yield runner.key(pygame.K_ESCAPE)
            yield []
            for enabled in (False, True):
                yield runner.click(runner.last["settings_buttons"]["autosave"])
                yield []
                self.assertEqual(d["ui_overlay"], "settings")
                self.assertIs(settings.autosave_enabled, enabled)
                self.assertFalse(saves.get_save_path(1).exists())
                self.assertEqual(c.active_save_slot, 1)
            yield runner.key(pygame.K_ESCAPE)
            d["story_manager"].start_scene_14()
            d["finish_dialogue_and_open_ready_puzzle"]()
            self.assertEqual(c.last_autosave_result.status, "saved")
            path = saves.get_save_path(1)
            original = path.read_bytes()
            with patch.object(saves, "_write_slot") as write:
                c.selected_slot = 1
                d["handle_save_action"](("load", 1))
                yield []
                self.assertTrue(settings.autosave_enabled)
                self.assertFalse(c.autosave_active_slot(SIZE))
                d["apply_developer_preset"]("chapter2_scene14")
                d["story_manager"].finish_chapter2()
                self.assertFalse(c.autosave_active_slot(SIZE))
                self.assertEqual(c.last_autosave_result.status, "blocked")
                write.assert_not_called()
            self.assertEqual(path.read_bytes(), original)

        runner.run_loop(frames)

