"""SAVE-03 欄位設定、遷移及實際欄位繪製。"""
import os
import unittest
from unittest.mock import patch

from test import test_save_ui
from controllers.save_controller import SaveController
from controllers.settings_controller import SettingsController
from game_states import GAME_OVER
from localization import get_language, set_language, translate
from managers import save_manager as saves


class SlotPreferences(unittest.TestCase):
    def setUp(self):
        view = self.view = test_save_ui.SavePresentationTests()
        self.addCleanup(view.doCleanups)
        self.addCleanup(set_language, get_language())
        view.setUp()
        self.game = view.fixture.game
        self.formal = True
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(view.fixture.legacy.parent)))
        self.restart()
        self.settings.path.parent.mkdir(exist_ok=True)
        self.addCleanup(self.settings.path.parent.rmdir)
        self.addCleanup(self.settings.path.unlink, missing_ok=True)

    def restart(self):
        self.settings = SettingsController()
        self.c = self.view.c = SaveController(game=self.game, settings=self.settings,
                                             formal_play=lambda: self.formal)

    def action(self, operation, slot):
        self.c.execute_action((operation, slot), screen_size=(800, 600),
                              restore_loaded_session=lambda session: None, start_new_game=lambda: None)

    def flags(self):
        self.c.open_slots("load")
        return [info.get("autosave_enabled") for info in self.c.slots.values()]

    def test_migration_restart_and_switch(self):
        self.assertFalse(self.settings.autosave_enabled)
        self.settings.toggle_autosave()
        for i in (1, 2):
            saves.save_game(self.game, i)
        saves.get_save_path(1).replace(saves.LEGACY_SAVE_PATH)
        self.restart()
        self.settings.toggle_autosave()
        self.assertEqual(self.flags(), [True, True, None])
        self.action("new", 3)
        self.assertFalse(self.settings.autosave_enabled)
        self.action("save", 3)
        path = saves.get_save_path(2)
        before = path.read_bytes(), path.stat().st_mtime_ns
        self.action("load", 2)
        self.settings.toggle_autosave()
        self.settings.volume = 27
        self.assertEqual(before, (path.read_bytes(), path.stat().st_mtime_ns))
        self.restart()
        self.assertEqual(self.flags(), [True, False, False])
        for i, value in ((1, True), (3, False), (2, False)):
            self.action("load", i)
            self.assertIs(self.settings.autosave_enabled, value)

    def test_copy_cancel_failure_delete(self):
        self.action("new", 1)
        self.settings.toggle_autosave()
        self.assertFalse(saves.SAVE_DIR.exists())
        self.action("save", 1)
        self.action("save", 2)
        self.settings.toggle_autosave()
        self.action("save", 3)
        self.assertEqual(self.flags(), [True, False, False])
        self.c.open_slots("save")
        self.c.activate(1)
        self.c.back()
        with patch.object(saves, "_write_slot", side_effect=OSError):
            self.action("save", 1)
        with patch.object(saves, "reset_save", side_effect=OSError):
            self.action("reset", 2)
        self.assertEqual(self.c.active_save_slot, 3)
        self.assertEqual(self.flags(), [True, False, False])
        self.action("save", 1)
        self.action("reset", 2)
        self.restart()
        self.assertEqual(self.flags(), [False, None, False])
        self.assertNotIn("autosave_slot_2", self.settings.path.read_text())

    def test_isolation_and_uncommitted_new_game(self):
        self.assertFalse(self.c.can_change_autosave())
        self.assertNotIn("autosave", self.view.gui.draw_settings_overlay(
            self.view.screen, (-1, -1), 50, autosave_scope="locked"))
        self.action("new", 1)
        self.action("save", 1)
        self.settings.toggle_autosave()
        before = self.settings.path.read_bytes()
        with patch.object(self.c, "trial_mode", lambda: True):
            self.action("reset", 1)
            self.assertTrue(saves.get_save_path(1).exists())
            self.assertFalse(self.c.can_change_autosave())
        for target, attr, value in ((self, "formal", False), (self.game, "demo_mode", True),
                                    (self.game, "chapter3_trial", True), (self.game, "egg_save_locked", True),
                                    (self.game, "game_state", GAME_OVER)):
            with self.subTest(attr=attr), patch.object(target, attr, value):
                self.assertFalse(self.c.can_change_autosave())
                self.settings.toggle_autosave()
                self.assertTrue(self.settings.autosave_enabled)
                self.assertEqual(self.settings.path.read_bytes(), before)
        self.action("new", 1)
        self.assertFalse(self.settings.autosave_enabled)
        self.settings.toggle_autosave()
        self.settings.toggle_autosave()
        self.assertTrue(self.flags()[0])

    def test_rows(self):
        self.action("new", 1)
        self.action("save", 1)
        saves.get_save_path(3).write_bytes(b"{")
        for lang in ("zh-TW", "en"):
            set_language(lang)
            for enabled in (False, True):
                if self.settings.autosave_enabled != enabled:
                    self.settings.toggle_autosave()
                for operation in ("new", "save", "load"):
                    self.c.open_slots(operation)
                    with patch.object(self.view.view, "_text", wraps=self.view.view._text) as draw:
                        buttons = self.view.draw()
                    labels = [c.args for c in draw.call_args_list if c.args[1].startswith("自動存檔：")]
                    self.assertEqual(len(labels), 1)
                    screen, text, box, size = labels[0][:4]
                    self.assertEqual(text, "自動存檔：開啟" if enabled else "自動存檔：關閉")
                    self.assertTrue(buttons[1].contains(box))
                    self.assertLessEqual(self.view.view._font(screen, size).size(translate(text))[0], box.width)
                    self.assertEqual(tuple(buttons[1]), (111, 150, 578, 86))
                    self.c.handle_navigation("down")
                    self.assertEqual(self.c.focused_slot, 2)
                    self.c.handle_navigation("enter")
                    self.assertEqual(self.c.selected_slot, 2)
                    self.c.back()
                    self.c.handle_click(1)
                    self.assertEqual(self.c.selected_slot, 1)
