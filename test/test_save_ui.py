import json
import os
from datetime import datetime
from itertools import combinations
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.save_controller import SaveController
from game_states import SPACE, SUCCESS
from managers import save_manager as saves
from managers.ending_manager import ENDINGS
from test import test_save_slots, test_egg_integration
from ui.game_ui import GameUI
from ui.save_ui import SaveUI, ENDING_SCENES, saved_time


class SavePresentationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_save_slots.SaveSlotTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        pygame.init()
        self.addCleanup(pygame.quit)
        self.screen = pygame.display.set_mode((800, 600))
        data = Path(__file__).resolve().parents[1] / "data"
        layout, levels = (json.loads((data / name).read_text(encoding="utf8"))
                          for name in ("ui_layout.json", "levels.json"))
        self.gui = GameUI(layout, levels, {})
        self.view = SaveUI(self.gui)
        self.c = SaveController()
        self.c.open_slots("load")

    def draw(self, mouse=(-1, -1)):
        self.screen.fill("black")
        return self.view.draw(self.screen, mouse, self.c)

    def test_frame_sources_and_cache(self):
        with patch.object(self.view, "_frame", wraps=self.view._frame) as frame:
            self.draw()
        self.assertEqual([call.args[2] for call in frame.call_args_list],
                         ["console", "button", "save_slot", "button", "save_slot",
                          "button", "save_slot", "warning", "button"])
        for key in ("frames.console", "frames.button", "frames.save_slot", "frames.warning", "icons.save"):
            self.assertIsNotNone(self.view._asset(key))
        game = self.fixture.game
        for room in ("T7", "D2"):
            game.enter_space(room)
            saves.save_game(game, 1, screenshot_surface=self.screen)
            self.c.open_slots("load")
            self.draw()
            path = self.gui.ui_layout["spaces"][room]["background"]["asset"]
            self.assertIn(path, {k[0] for k in self.view.thumbnails})
            with patch.object(pygame.image, "load", side_effect=AssertionError):
                self.draw()
        self.assertEqual(len(self.view.thumbnails), 2)

    def test_rooms_endings_and_variants(self):
        info = dict(metadata={}, game_state=SPACE)
        for room, space in self.gui.ui_layout["spaces"].items():
            title, path = self.view.location(dict(info, current_space=room))
            self.assertIn("章", title)
            self.assertEqual(path, space["background"]["asset"])
            self.assertIsNotNone(self.gui.load_image(path))
        info.update(current_space="D2", chapter3_mechanisms=dict(tap_open=True, drain_open=False, tank_drained=True))
        self.assertIn("通電", self.view.location(info)[1])
        self.assertEqual(set(ENDING_SCENES.values()), set(ENDINGS))
        for scene, ending in ENDING_SCENES.items():
            label, path = self.view.location(dict(info, current_scene=scene))
            self.assertIn(ENDINGS[ending]["title"], label)
            self.assertIsNotNone(self.gui.load_image(path))
            if "art" in ENDINGS[ending]:
                self.assertEqual(path, ENDINGS[ending]["art"])
            elif ending == "tomorrow":
                self.assertEqual(path, self.gui.ui_layout["spaces"]["C4_WARD"]["background"]["asset"])
        for scene in ("intro", "scene_15", "chapter_1_end", "chapter_2_end", "chapter_3_end"):
            label, path = self.view.location(dict(metadata={}, current_scene=scene))
            self.assertIsNotNone(self.gui.load_image(path))
            if scene.endswith("_end"):
                self.assertIn("已完成", label)

    def test_legacy_read_only(self):
        path = self.fixture.legacy
        data = dict(solved_puzzles=[], save_metadata=dict(chapter_name="Chapter 2", space_name="T+0／307病房"))
        path.write_text(json.dumps(data), encoding="utf8")
        os.utime(path, (1000000000, 1000000000))
        before = path.read_bytes()
        with patch.object(saves, "load_game", side_effect=AssertionError):
            info = saves.get_save_slot_info(1)
            self.assertIn("T+0", self.view.location(info)[1])
            self.assertEqual(saved_time(info["metadata"]), datetime.fromtimestamp(1000000000).strftime("%m/%d %H:%M"))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(path.stat().st_mtime, 1000000000)
        self.assertEqual(saved_time({"saved_at": "2026-12-20T15:23:11"}), "12/20 15:23")

    def test_delete_button_and_cancel(self):
        path = saves.get_save_path(2)
        path.parent.mkdir()
        path.write_bytes(b"{")
        self.c.open_slots("load")
        buttons = self.draw()
        mouse = buttons["reset"].center
        before = pygame.image.tobytes(self.screen, "RGB")
        self.assertEqual(self.draw(mouse), buttons)
        self.assertNotEqual(before, pygame.image.tobytes(self.screen, "RGB"))
        self.c.handle_click(next(k for k, r in buttons.items() if r.collidepoint(mouse)))
        self.assertEqual(self.c.mode, "delete_select")
        self.assertEqual(set(self.draw()), {2, "back"})
        before = self.c.focused_slot, self.c.delete_click_slot
        self.c.handle_click(3)
        self.assertEqual((self.c.focused_slot, self.c.delete_click_slot), before)
        self.c.handle_click(2)
        self.c.handle_click(2)
        self.assertEqual(self.c.mode, "delete_confirm_1")
        self.c.handle_click("delete")
        self.assertEqual(self.c.mode, "delete_confirm_2")
        self.c.handle_navigation("escape")
        self.c.handle_click("cancel")
        self.c.handle_navigation("escape")
        self.assertEqual(path.read_bytes(), b"{")
        self.assertEqual(self.c.mode, "slots")

    def test_layout_all_modes(self):
        self.c.selected_slot = 1
        self.c.slots[1].update(exists=True, status="DATA", metadata=dict(chapter=2, space_name="測試" * 120,
                                                                        saved_at="2026-12-20T15:23:41"))
        self.c.operation = "new"
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            self.screen = pygame.display.set_mode(size)
            for mode in ("start", "slots", "delete_select", "confirm", "overwrite", "return",
                         "saved", "error", "deleted", "delete_error", "delete_confirm_1", "delete_confirm_2"):
                self.c.show(mode)
                with patch.object(self.view, "_text", wraps=self.view._text) as text:
                    buttons = self.draw()
                for a, b in combinations(buttons.values(), 2):
                    self.assertFalse(a.colliderect(b))
                for rect in buttons.values():
                    self.assertTrue(self.screen.get_rect().contains(rect))
                for call in text.call_args_list:
                    _, label, box, size_px = call.args[:4]
                    self.assertNotRegex(label, "SLOT|NO DATA|NO IMAGE|PLAY TIME|CURRENT|CORRUPTED")
                    if len(label) < 120:
                        self.assertLessEqual(self.view._font(self.screen, size_px).size(label)[0], box.width)
                if mode == "slots":
                    self.assertEqual([k for k in buttons if isinstance(k, int)], [1, 2, 3])
                    self.assertEqual(len({buttons[k].height for k in (1, 2, 3)}), 1)

    def test_menu_audio(self):
        runner = test_egg_integration.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        runner.run_loop(lambda d: self.frames(d, runner))

    def frames(self, d, runner):
        yield []
        a = d["audio"]
        a.play_sfx = Mock(wraps=a.play_sfx)
        with patch.object(pygame.mixer.music, "play", wraps=pygame.mixer.music.play) as play:
            self.assertNotIn("load", runner.last["menu_buttons"])
            yield runner.click(runner.last["menu_buttons"]["start"])
            yield []
            yield runner.click(d["save_buttons"]["load"])
            yield []
            self.assertEqual(d["save_controller"].operation, "load")
            a.play_sfx.assert_any_call("SFX_ui_select")
            yield runner.click(d["save_buttons"]["reset"])
            self.assertEqual(d["save_controller"].mode, "delete_select")
            for _ in range(3):
                yield runner.key(pygame.K_ESCAPE)
            yield []
            a.play_sfx.assert_any_call("SFX_ui_back")
            self.assertFalse(any(c.args[0] == "SFX_ui_save" for c in a.play_sfx.call_args_list))
            play.assert_not_called()
        yield runner.click(runner.last["menu_buttons"]["start"])
        self.assertEqual(d["save_controller"].mode, "start")
        yield runner.key(pygame.K_RETURN)
        self.assertEqual(d["save_controller"].operation, "new")
        yield runner.key(pygame.K_RETURN)
        yield runner.key(pygame.K_RETURN)
        self.assertEqual(d["save_controller"].active_save_slot, 1)
        self.assertEqual(d["ui_screen"], d["UI_GAME"])
        d["open_game_save"]()
        yield []
        self.assertEqual(d["save_controller"].operation, "save")

    def test_water_ending_manual_save(self):
        runner = test_egg_integration.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        runner.run_loop(lambda d: self.ending_frames(d, runner))

    def ending_frames(self, d, runner):
        yield []
        d["start_new_game"]()
        game, audio, controller = d["game"], d["audio"], d["save_controller"]
        game.current_scene = "water_world_end"
        game.chapter = 3
        game.complete_event("ending_water_world")
        game.current_space = None
        game.game_state = SUCCESS
        d["story_manager"].register_water_ending = Mock()
        yield []
        yield []
        audio.play_sfx = Mock(wraps=audio.play_sfx)
        yield runner.click(runner.last["ending_buttons"]["menu"])
        yield []
        yield runner.click(d["save_buttons"]["save"])
        yield []
        self.assertEqual(controller.operation, "save")
        yield runner.click(d["save_buttons"][1])
        yield []
        with patch.object(controller, "_save", side_effect=OSError):
            yield runner.key(pygame.K_RETURN)
            yield []
            self.assertEqual(controller.mode, "error")
            audio.play_sfx.assert_any_call("SFX_ui_invalid")
            self.assertFalse(saves.get_save_path(1).exists())
        self.addCleanup(saves.get_thumbnail_path(1).unlink, missing_ok=True)
        for _ in range(3):
            yield runner.key(pygame.K_RETURN)
        yield []
        self.assertEqual(d["ui_screen"], d["UI_MENU"])
        self.assertEqual(sum(c.args[0] == "SFX_ui_save" for c in audio.play_sfx.call_args_list), 1)
        info = saves.get_save_slot_info(1)
        self.assertEqual((info["current_scene"], info["current_space"]), ("exploration", "D2"))
        self.assertNotIn("ending_water_world", info["story_events"])
        legacy = dict(info, current_scene="water_world_end")
        self.assertEqual(d["save_ui"].location(legacy)[1], ENDINGS["water_world"]["art"])
