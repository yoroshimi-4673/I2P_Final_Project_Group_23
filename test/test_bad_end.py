import json
import unittest
from copy import deepcopy
from dataclasses import asdict
from unittest.mock import patch

from game_states import CHOICE, DIALOGUE, SUCCESS
from managers import save_manager as saves
from managers.ending_manager import ENDINGS
from story.chapter3_story import BAD_END
from test import test_egg_integration as eggs

pygame = eggs.pygame


class BadEndTests(unittest.TestCase):
    capture = None

    def run_frames(self, scenario):
        self.runner = eggs.MainLoopTests()
        self.addCleanup(self.runner.doCleanups)
        self.runner.run_loop(scenario)

    def test_unlock_retry_and_save(self):
        self.run_frames(self.formal)

    def test_trials_and_legacy(self):
        self.run_frames(self.trials)

    def finish(self, d):
        g = d["game"]
        self.assertEqual(g.current_scene, "scene_18_c")
        d["skip_current_dialogue"]()
        self.assertIsNone(d["story_manager"].finish_dialogue_action())
        archive = d["ending_manager"]
        before = archive.unlocked()
        seen = set()
        for _ in range(100):
            self.assertEqual(g.game_state, DIALOGUE)
            self.assertEqual(archive.unlocked(), before)
            seen.add(d["dialogue_controller"].current_index)
            d["advance_current_dialogue"]()
            if g.game_state == SUCCESS:
                break
        self.assertEqual(seen, {0, 1, 2})
        self.assertEqual((g.game_state, g.current_scene), (SUCCESS, BAD_END))
        yield []

    def formal(self, d):
        yield []
        g, controller = d["game"], d["save_controller"]
        archive = d["ending_manager"]
        self.assertEqual(len(archive.entries()), 6)
        old = set(ENDINGS) - {"bad_end_01"}
        for key in old:
            archive.unlock(key)
        action = d["handle_save_action"]
        action(("new", 1))
        d["settings_controller"].autosave_enabled = False
        d["developer_controller"]._chapter3_choices()
        snapshot = deepcopy(g.chapter3_retry)
        path = saves.get_save_path(1)
        key, click = self.runner.key, self.runner.click
        yield []
        for attempt in range(2):
            yield key(pygame.K_c)
            yield []
            self.assertEqual(archive.unlocked(), old if not attempt else set(ENDINGS))
            yield from self.finish(d)
            self.assertEqual(archive.unlocked(), set(ENDINGS))
            self.assertEqual(g.unlocked_endings, set(ENDINGS))
            self.assertFalse(path.exists())
            buttons = self.runner.last["ending_buttons"]
            self.assertEqual(set(buttons), {"retry", "archive", "menu"})
            if attempt:
                self.assertEqual(archive.path.read_bytes(), first)
                break
            first = archive.path.read_bytes()
            if self.capture:
                self.capture("ending", d["screen"])
            yield key(pygame.K_RIGHT)
            yield key(pygame.K_RETURN)
            yield []
            self.assertEqual(d["ui_screen"], d["UI_ENDING_CODEX"])
            if self.capture:
                self.capture("archive", d["screen"])
            yield click(d["ending_codex_buttons"]["bad_end_01"])
            yield []
            self.assertEqual(d["ending_codex_selection"], "bad_end_01")
            for _ in range(2):
                yield click(d["ending_codex_buttons"]["back"])
                yield []
            g.add_item("after_branch")
            yield click(buttons["retry"])
            yield []
            self.check_retry(g, snapshot)
            if self.capture:
                self.capture("retry", d["screen"])
        for cancel in (True, False):
            if cancel:
                yield key(pygame.K_LEFT)
                yield key(pygame.K_RETURN)
            else:
                yield click(buttons["menu"])
            yield []
            self.assertEqual(controller.mode, "return")
            if cancel:
                yield key(pygame.K_ESCAPE)
                yield []
                self.assertIsNone(d["ui_overlay"])
                self.assertEqual((g.current_scene, g.chapter3_retry), (BAD_END, snapshot))
        yield click(d["save_buttons"]["save"])
        yield []
        yield click(d["save_buttons"][1])
        yield []
        with patch.object(saves, "_write_slot", side_effect=OSError):
            yield key(pygame.K_RETURN)
            yield []
            self.assertEqual(controller.mode, "error")
            self.assertEqual((d["ui_screen"], g.current_scene), (d["UI_GAME"], BAD_END))
            self.assertFalse(path.exists())
        g.add_item("after_branch")
        for _ in range(3):
            yield key(pygame.K_RETURN)
        yield []
        self.assertEqual(controller.mode, "saved")
        data = json.loads(path.read_bytes())
        self.assertEqual(data["current_scene"], "scene_18_choice")
        self.assertNotIn("after_branch", data["inventory"])
        self.assertFalse(saves.get_thumbnail_path(1).exists())
        yield key(pygame.K_RETURN)
        yield []
        self.assertEqual(d["ui_screen"], d["UI_MENU"])
        action(("load", 1))
        yield []
        self.check_retry(g, snapshot)
        self.assertEqual(g.unlocked_endings, set(ENDINGS))

    def check_retry(self, g, snapshot):
        self.assertEqual((g.game_state, g.current_scene), (CHOICE, "scene_18_choice"))
        for field, value in snapshot["progress"].items():
            self.assertEqual(getattr(g, field), value, field)
        self.assertEqual(asdict(g.chapter3_mechanisms), snapshot["mechanisms"])
        for field, value in snapshot["collapse"].items():
            self.assertEqual(getattr(g.collapse, field), value)
        self.assertIsNone(g.counting)
        self.assertIsNone(g.chapter4_route)

    def trials(self, d):
        yield []
        g = d["game"]
        path = saves.get_save_path(1)
        d["handle_save_action"](("new", 1))
        d["developer_controller"]._chapter3_choices()
        saves.save_game(g, 1)
        legacy = json.loads(path.read_bytes())
        legacy.update(game_state=DIALOGUE, current_scene=BAD_END)
        for missing in (False, True):
            if missing:
                legacy.pop("chapter3_retry")
            path.write_text(json.dumps(legacy), encoding="utf8")
            d["handle_save_action"](("load", 1))
            yield []
            self.assertEqual((g.current_scene, g.game_state), (BAD_END, SUCCESS))
            d["retry_chapter3"]()
            self.assertEqual(g.current_scene, "scene_18_choice")
        original = path.read_bytes()
        for enter in ("jump_to_gm_stage", "apply_developer_preset"):
            d[enter]("chapter3_c")
            yield []
            yield from self.finish(d)
            self.assertTrue(g.chapter3_trial)
            yield self.runner.click(self.runner.last["ending_buttons"]["retry"])
            yield []
            self.assertTrue(d["gm_trial_mode"])
            self.assertEqual(g.current_scene, "scene_18_choice")
            self.assertFalse(d["ending_manager"].path.exists())
            self.assertEqual(path.read_bytes(), original)
        d["start_chapter2_demo"]()
        scene = g.current_scene
        for enter in ("jump_to_gm_stage", "apply_developer_preset"):
            d[enter]("chapter3_c")
            self.assertTrue(g.demo_mode)
            self.assertEqual(g.current_scene, scene)
        self.assertFalse(d["ending_manager"].path.exists())
        self.assertEqual(path.read_bytes(), original)
