"""正式結局共用介面與手動回流。"""
import unittest
from unittest.mock import patch

import pygame

from game_states import DIALOGUE, SUCCESS
from localization import get_language, set_language
from managers import save_manager as saves
from managers.ending_manager import COMPLETED_ENDINGS, ENDINGS
from test import test_egg_integration as eggs


class EndUITests(unittest.TestCase):
    def run_game(self, scenario):
        self.addCleanup(set_language, get_language())
        self.runner = eggs.MainLoopTests()
        self.addCleanup(self.runner.doCleanups)
        self.runner.run_loop(scenario)

    def test_shared_layout(self):
        self.run_game(self.layout)

    def layout(self, d):
        yield []
        ui, screen = d["game_ui"], d["screen"]
        self.assertEqual(set(COMPLETED_ENDINGS.values()), set(ENDINGS))
        self.assertEqual(len(ENDINGS), 6)
        for lang in ("zh-TW", "en"):
            set_language(lang)
            for ending in ENDINGS:
                for gallery in (False, True):
                    with self.subTest(lang=lang, ending=ending, gallery=gallery):
                        with patch.object(ui, "draw_button", wraps=ui.draw_button) as draw:
                            controls = ui.draw_good_end_01(screen, (-1, -1), ending, from_codex=gallery)
                        self.assertEqual(controls, {"menu": pygame.Rect(290, 445, 220, 48)})
                        self.assertEqual(draw.call_args.args[1], "返回圖鑑" if gallery else "返回主選單")
            for reason in ("space_c_locked", "time_loop_broken", "white_wall_consumed_corridor"):
                self.assertEqual(ui.draw_game_over(screen, (-1, -1), reason), controls)

    def test_chapter_four_return(self):
        self.run_game(self.chapter_four)

    def chapter_four(self, d):
        yield []
        c, g = d["save_controller"], d["game"]
        action, key = d["handle_save_action"], self.runner.key
        settings = d["settings_controller"]
        for slot in saves.VALID_SAVE_SLOTS:
            self.runner.addCleanup(saves.get_save_path(slot).unlink, missing_ok=True)
            saves.save_game(g, slot)
        for ending in ENDINGS:
            d["ending_manager"].unlock(ending)
        g.unlocked_endings = set(ENDINGS)
        archive = d["ending_manager"].path.read_bytes()
        stages = ("chapter4_a_good_complete", "chapter4_b_complete", "chapter4_final_true", "chapter4_final_hidden")
        for number, stage in enumerate(stages):
            for enabled in (False, True):
                source = number % 3 + 1
                dest = source % 3 + 1 if enabled else source
                action(("new", source))
                settings.autosave_enabled = enabled
                self.assertTrue(d["developer_controller"].apply_preset(stage))
                g.chapter3_trial = False  # 預設只用於準備已通關的測試資料
                scene = g.current_scene
                self.assertEqual(g.game_state, SUCCESS)
                before = {i: saves.get_save_path(i).read_bytes() for i in saves.VALID_SAVE_SLOTS}
                yield []
                yield key(pygame.K_RIGHT)
                yield key(pygame.K_RETURN)
                yield []
                self.assertEqual(c.mode, "return")
                self.assertEqual(set(d["save_buttons"]), {"save", "discard", "no"})
                yield self.runner.click(d["save_buttons"]["no"])
                yield []
                self.assertEqual((g.current_scene, d["ui_overlay"]), (scene, None))
                yield self.runner.click(self.runner.last["ending_buttons"]["menu"])
                yield []
                action(c.activate("save"))
                self.assertEqual(c.focused_slot, source)
                action(c.activate(dest))
                action(c.activate("yes"))
                self.assertEqual(c.mode, "overwrite")
                with patch.object(saves, "_write_slot", side_effect=OSError):
                    action(c.activate("yes"))
                self.assertEqual((c.mode, g.current_scene, g.game_state), ("error", scene, SUCCESS))
                self.assertEqual(before, {i: saves.get_save_path(i).read_bytes() for i in before})
                action(c.back())
                self.assertIsNone(d["ui_overlay"])
                d["open_game_save"](return_after_save=True)
                for control in ("save", dest, "yes", "yes"):
                    action(c.activate(control))
                self.assertEqual(d["ui_screen"], d["UI_MENU"])
                for i in before:
                    if i != dest:
                        self.assertEqual(saves.get_save_path(i).read_bytes(), before[i])
                self.assertEqual(saves.get_save_slot_info(dest)["current_scene"], "intro")
                action(("load", dest))
                self.assertEqual((g.chapter, g.game_state, g.current_scene), (0, DIALOGUE, "intro"))
                self.assertEqual(d["dialogue_controller"].current_index, 0)
                self.assertEqual(d["story_manager"].dialogue_after_action, "start_first_choice")
                self.assertFalse(g.inventory or g.story_events or g.solved_puzzles or g.chapter4_route)
                self.assertEqual((c.active_save_slot, settings.autosave_enabled), (dest, enabled))
                self.assertEqual(g.unlocked_endings, set(ENDINGS))
                self.assertEqual(d["ending_manager"].path.read_bytes(), archive)
                self.assertIsNone(d["story_manager"].autosave_event)
