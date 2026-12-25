"""SAVE-02D continuous route and disk integrity checks."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import pygame

from managers import save_manager as saves
from test import test_egg_integration as eggs, test_autosave_settings as settings


def snapshot():
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in saves.SAVE_DIR.iterdir()}


class FinalAutosave(unittest.TestCase):
    def test_routes(self):
        names = unittest.defaultTestLoader.getTestCaseNames(eggs.routes.FullGameRoutes)
        self.assertEqual(len(names), 7)
        for name, branch, count in zip(names, "ABCCCCC", (5, 4, 6, 6, 7, 7, 6)):
            for enabled in (True, False):
                with self.subTest(route=name, enabled=enabled):
                    fixture = eggs.IntegrationTests()
                    self.addCleanup(fixture.doCleanups)
                    fixture.setUp()
                    self.check_route(fixture, name, branch, count, enabled)
                    fixture.doCleanups()

    def check_route(self, f, name, branch, count, enabled):
        r, c = f.r, f.save
        r.settings.autosave_enabled = enabled
        c.player = f.p
        r.f.open = f.explore
        expected = [f"AS-{i:02}" for i in range(1, 9)]
        expected += [f"AS-{branch}{i:02}" for i in range(1, count + 1)]
        writes = []
        write = saves._write_slot

        def record(path, data, *args, **kwargs):
            self.assertEqual(path, saves.get_save_path(1))
            write(path, data, *args, **kwargs)
            self.assertEqual(saves.get_save_slot_info(1)["status"], "DATA")
            saved = json.loads(path.read_bytes())
            key = saved["session"]["checkpoint_id"]
            writes.append(key)
            self.assertEqual(writes, expected[:len(writes)])
            if key in ("AS-03", "AS-06"):
                for reward in eggs.REWARDS[:4 if key == "AS-03" else None]:
                    self.assertIn(reward, saved["inventory"])
                    self.assertIn(reward, saved["discovered_items"])

        # Mirror game_home's frame boundaries around the synchronous route driver.
        read = r.read_dialogue
        finish = r.chapter.finish_parkour_section
        board = r.chapter.board_action

        def dialogue():
            read()
            if c.pending_checkpoint_id:
                if c.pending_checkpoint_id == "AS-03":
                    f.maps.place_player(f.p, f.g.current_space, f.v, entry_object_id="ch2_terminal")
                else:
                    f.spawn()
                c.finish_map_checkpoint((800, 600), f.v.get_size())

        def section():
            done = finish()
            if done:
                c.autosave_active_slot((800, 600))
            return done

        def imprint(action):
            done = board(action)
            if done and f.g.day_cycle.complete:
                f.story.mark_checkpoint("AS-B04")
                c.autosave_active_slot((800, 600))
            return done

        r.f.finish = r.read_dialogue = dialogue
        with patch.object(saves, "_write_slot", record), patch.object(
            r.chapter, "finish_parkour_section", section
        ), patch.object(r.chapter, "board_action", imprint):
            getattr(r, name)()
        self.assertEqual(writes, expected if enabled else [])
        self.assertEqual(saves.get_save_path(1).exists(), enabled)
        if enabled:
            data = json.loads(saves.get_save_path(1).read_bytes())
            self.assertEqual(data["session"]["checkpoint_id"], expected[-1])
            self.assertNotEqual(data["current_scene"], f.g.current_scene)

    def test_atomic_faults(self):
        f = settings.AutosaveTests()
        self.addCleanup(pygame.quit)
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.settings.toggle_autosave()
        for slot in range(1, 4):
            saves.save_game(f.g, slot, screenshot_surface=f.screen)
        before = snapshot()
        for target, attr, error in (
            (Path, "write_text", OSError("disk full")),
            (Path, "replace", PermissionError()),
            (saves, "NamedTemporaryFile", OSError()),
            (json, "dumps", TypeError()),
            (saves, "_read_slot", ValueError()),
        ):
            with self.subTest(attr=attr):
                f.story.start_scene_14()
                f.story.finish_chapter2()
                with patch.object(pygame.time, "get_ticks", return_value=0) as clock:
                    with patch.object(target, attr, side_effect=error) as fault, self.assertLogs(level="WARNING"):
                        f.attempt("failed")
                        fault.assert_called_once()
                    for ms in (0, 1000, 1999, 2000):
                        clock.return_value = ms
                        f.attempt("duplicate")
                        self.assertEqual(f.c.notice_lines(), ("自動存檔失敗", "請手動存檔") if ms < 2000 else None)
                self.assertEqual(snapshot(), before)
                self.assertEqual(saves.get_save_slot_info(2)["status"], "DATA")
        f.story.start_scene_14()
        f.story.finish_chapter2()
        f.attempt("saved")

    def test_switch_slots_and_settings(self):
        r = eggs.MainLoopTests()
        self.addCleanup(r.doCleanups)

        def frames(d):
            yield []
            action = d["handle_save_action"]
            c, s = d["save_controller"], d["settings_controller"]
            r.addCleanup(s.path.unlink, missing_ok=True)
            g = d["game"]
            for slot in (1, 2, 3):
                r.addCleanup(saves.get_save_path(slot).unlink, missing_ok=True)
                r.addCleanup(saves.get_thumbnail_path(slot).unlink, missing_ok=True)
                action(("new", slot))
                if slot > 1:
                    d["skip_current_dialogue"]()
                if slot == 3:
                    d["story_manager"].start_scene_14()
                c.open_ingame(d["screen"])
                action(("save", slot))
                c.close()
            self.assertEqual(len(snapshot()), 6)
            action(("load", 1))
            before = snapshot()
            d["skip_current_dialogue"]()
            self.assertEqual(snapshot(), before)
            s.autosave_enabled = True
            yield []
            self.assertEqual(snapshot(), before)
            for slot in (1, 2, 3):
                if slot == 2:
                    action(("load", 2))
                    self.assertFalse(s.autosave_enabled)  # 第一欄的設定不應跟著讀檔
                    s.toggle_autosave()
                if slot == 3:
                    c.open_ingame(d["screen"])
                    action(("save", 3))
                    c.close()
                self.assertEqual(c.active_save_slot, slot)
                self.assertTrue(s.autosave_enabled)
                before = snapshot()
                d["story_manager"].start_scene_14()
                with patch.object(pygame.time, "get_ticks", return_value=0) as clock:
                    d["skip_current_dialogue"]()
                    for ms in (0, 1000, 1999, 2000):
                        clock.return_value = ms
                        self.assertEqual(c.notice_lines(), ("自動存檔完成", f"存檔 {slot}") if ms < 2000 else None)
                after = snapshot()
                self.assertEqual({k for k in before if after[k] != before[k]}, {f"slot_{slot}.json"})
                self.assertEqual(g.current_scene, "scene_15")
                self.assertEqual(saves.get_save_slot_info(slot)["status"], "DATA")
            s.autosave_enabled = False
            d["story_manager"].start_scene_14()
            d["skip_current_dialogue"]()
            self.assertEqual(snapshot(), after)
            action(("reset", 1))
            self.assertEqual(c.active_save_slot, 3)
            action(("load", 1))
            self.assertEqual(c.active_save_slot, 3)
            saves.get_save_path(2).write_bytes(b"{")
            action(("load", 2))
            self.assertEqual(c.active_save_slot, 3)
            action(("reset", 3))
            self.assertIsNone(c.active_save_slot)
            s.autosave_enabled = True
            d["story_manager"].start_scene_14()
            d["skip_current_dialogue"]()
            self.assertIsNone(c.notice_lines())
            self.assertFalse(saves.get_save_path(3).exists())

        r.run_loop(frames)

    def test_water_without_autosave(self):
        r = eggs.MainLoopTests()
        self.addCleanup(r.doCleanups)

        def frames(d):
            yield []
            d["handle_save_action"](("new", 1))
            d["developer_controller"]._chapter3_d2_initial()
            yield []
            yield []
            self.assertFalse(d["settings_controller"].autosave_enabled)
            d["map_manager"].place_player(d["player"], "D2", d["vp_surface"], entry_object_id=eggs.FILTER)
            yield []
            yield r.key(pygame.K_e)
            yield []
            yield r.click(r.last["interaction_buttons"]["activate"])
            yield []
            water = d["story_manager"].water
            tick = water.start
            water.clock = lambda: tick
            for _ in range(15):
                d["dialogue_controller"].complete_current_line()
                tick += 1100
                yield r.key(pygame.K_RETURN)
                yield []
            yield []
            self.assertEqual(d["game"].current_scene, eggs.END)
            self.assertEqual(d["ending_manager"].unlocked(), {"water_world"})
            self.assertFalse(saves.get_save_path(1).exists())
            self.assertIsNone(d["save_controller"].notice_lines())

        r.run_loop(frames)
