"""Exercise the production loop, event dispatch, disk round trips and UI."""
import json
import unittest
from unittest.mock import patch

import pygame

from game_states import DIALOGUE, SPACE
from managers import save_manager as saves
from mechanisms.chapter4.day_cycle import ACTIVITIES, EMBLEMS
from mechanisms.chapter4.lab_investigation import INVESTIGATIONS, PALM
from story.chapter4_story import CHECKPOINTS, FUTURE_REPLY, LAST_RECORD
from story.water_ending import FILTER
from test import test_chapter2_flow as flow, test_egg_integration as eggs
from test.test_parkour import traverse, walk_to


class ChapterFourSaves(unittest.TestCase):
    capture = None

    def test_memories_and_runs(self):
        self.run_game("A")

    def test_first_day(self):
        self.run_game("B")

    def test_both_coordinates(self):
        self.run_game("C")

    def test_water_and_notices(self):
        self.run_game("W")

    def test_disabled(self):
        for route in "ABCW":
            with self.subTest(route=route):
                self.run_game(route, False)

    def run_game(self, route, enabled=True):
        r = eggs.MainLoopTests()
        try:
            r.run_loop(lambda d: self.frames(d, r, route, enabled))
        finally:
            r.doCleanups()

    def frames(self, d, r, route, enabled):
        yield []
        f = flow.Chapter2FlowTests()
        f.screen = d["screen"]
        f.ui = d["interaction_ui"]
        f.interaction = d["interaction_controller"]
        f.dialogue = d["dialogue_controller"]
        f.advance = d["advance_current_dialogue"]
        g, c, story = d["game"], d["save_controller"], d["story_manager"]
        ch = story.chapter4
        action = d["handle_save_action"]
        path = saves.get_save_path(1)
        settings = d["settings_controller"]
        settings.autosave_enabled = enabled
        action(("new", 1))

        def snap(key):
            if self.capture and enabled:
                self.capture(key, f.screen)

        def drain():
            for _ in range(10):
                if g.game_state != DIALOGUE or f.dialogue.finished:
                    return
                f.read_current_dialogue()
            self.fail(g.current_scene)

        def interact(obj, control):
            f.open(obj)
            f.click(control)

        def verify(key):
            yield []
            result = c.last_autosave_result
            self.assertEqual((result.checkpoint_id, result.slot), (key, 1), (g.current_scene, result))
            if not enabled:
                self.assertEqual(result.status, "inactive")
                self.assertFalse(path.exists())
                self.assertIsNone(c.notice_lines())
                return
            self.assertEqual(result.status, "saved", key)
            raw = path.read_bytes()
            data = json.loads(raw)
            self.assertEqual(data["session"]["checkpoint_id"], key)
            self.assertEqual(saves.get_save_slot_info(1)["status"], "DATA")
            if key in CHECKPOINTS:
                self.assertEqual((data["current_scene"], data["game_state"], data["current_space"]),
                                 CHECKPOINTS[key][1:])
            with patch.object(saves, "_write_slot") as write:
                self.assertFalse(c.autosave_active_slot((800, 600)))
                action(("load", 1))
                self.assertIsNone(c.mode)
                self.assertIsNone(c.notice_lines())
                if key == "AS-A02":
                    self.assertFalse(d["parkour_keys"] or d["parkour_jump"] or g.parkour.time)
                    self.assertEqual((g.parkour.section, g.parkour.completed), (0, []))
                yield []
                yield []
                write.assert_not_called()
                self.assertEqual(path.read_bytes(), raw)
            for field in ("current_scene", "current_space", "game_state", "chapter4_route", "inventory",
                          "discovered_items", "solved_puzzles"):
                self.assertEqual(getattr(g, field), data.get(field), (key, field))
            if g.current_space:
                self.assertEqual(data["session"]["player_viewport_size"], [524, 393])
                player = d["player"]
                self.assertEqual((*player.rect.topleft, player.direction),
                                 tuple(data["player"][k] for k in ("x", "y", "direction")), key)
            else:
                self.assertNotIn("player_viewport_size", data["session"])
                self.assertTrue(all(v is None for v in data["player"].values()))
            snap(key)

        if route == "W":
            d["developer_controller"]._chapter3_d2_drained()
            yield []
            player = d["player"]
            d["map_manager"].place_player(player, "D2", d["vp_surface"], entry_object_id=FILTER)
            yield []
            yield r.key(pygame.K_e)
            yield []
            yield r.click(r.last["interaction_buttons"]["back"])
            self.assertFalse(path.exists())
            self.assertFalse(story.start_water(f.ui))
            self.assertIsNone(c.notice_lines())
            yield r.key(pygame.K_e)
            yield []
            yield r.click(r.last["interaction_buttons"]["activate"])
            self.assertTrue(story.water and g.egg_save_locked)
            self.assertEqual(path.exists(), enabled)
            if not enabled:
                self.assertIsNone(c.notice_lines())
                return
            yield from verify("AS-W01")
            self.assertEqual((g.game_state, g.current_space), (SPACE, "D2"))
            self.assertTrue(g.chapter3_mechanisms.tank_drained)
            self.assertFalse(g.has_event("ending_water_world"))
            raw = path.read_bytes()
            interact("d_tank", "operate")
            self.assertTrue(g.has_item("d_handle"))
            action(("load", 1))
            yield []
            yield r.key(pygame.K_e)
            yield []
            with patch.object(saves, "_write_slot", side_effect=OSError("full")) as write, self.assertLogs(level="WARNING"):
                yield r.click(r.last["interaction_buttons"]["activate"])
                yield []
                write.assert_called_once()
            self.assertTrue(story.water and g.egg_save_locked)
            self.assertEqual(path.read_bytes(), raw)
            self.assertEqual(c.notice_lines(), ("自動存檔失敗", "請手動存檔"))
            snap("notice-failure")
            d["open_game_save"](return_after_save=True)
            self.assertIsNone(c.notice_lines())
            return

        getattr(d["developer_controller"], "_chapter3_end_" + route.lower())()
        self.assertTrue(story.chapter3.continue_to_chapter4())
        drain()
        yield from verify("AS-" + route + "01")

        if route == "A":
            self.assertFalse(g.memory_doors.viewed_memories)
            for door in ("T-3", "T+0", "T+7"):
                self.assertTrue(ch.open_memory(door))
                drain()
            self.assertTrue(ch.continue_memories())
            drain()
            yield from verify("AS-A02")
            self.assertTrue(g.memory_doors.link_completed)
            before = path.read_bytes() if enabled else None
            self.assertEqual(walk_to(g.parkour, g.parkour.level["goal"]), "retry")
            self.assertEqual(path.read_bytes() if path.exists() else None, before)
            for i in range(3):
                run = g.parkour
                self.assertEqual(traverse(run), "complete")
                with patch.object(run, "update", return_value="complete"):
                    yield []
                yield from verify(f"AS-A0{i+3}")
                self.assertEqual(g.parkour.completed, list(range(i+1)))
                drain()
            ending = "tomorrow"

        elif route == "B":
            self.assertEqual(g.day_cycle.activity, 0)
            for obj in ACTIVITIES:
                f.open(obj)
                drain()
            yield from verify("AS-B02")
            self.assertEqual(g.day_cycle.loop, 1)
            with patch.object(saves, "_write_slot") as write:
                for cmd in ("wax", "wait"):
                    self.assertTrue(ch.board_action(cmd))
                    drain()
                yield []
                self.assertEqual(g.day_cycle.loop, 2)
                write.assert_not_called()
            for cmd in ("wood", "wait"):
                self.assertTrue(ch.board_action(cmd))
                drain()
            yield from verify("AS-B03")
            self.assertTrue(ch.board_action("meal"))
            self.assertTrue(ch.board_error)
            self.assertEqual(g.day_cycle.prefix, [])
            for key in EMBLEMS:
                buttons = d["game_ui"].draw_day_board(f.screen.copy(), (-1, -1), g.day_cycle, ch.board_error)
                yield r.click(buttons[key])
            yield from verify("AS-B04")
            self.assertTrue(g.day_cycle.complete and not g.day_cycle.white_door)
            drain()
            ending = "first_day"

        else:
            self.assertFalse(g.lab_investigation.seen)
            for obj in INVESTIGATIONS:
                interact(obj, "back")
            f.open(PALM)
            drain()
            yield from verify("AS-C02")
            for cmd in ("carve", "present", "rub", "future", "reply"):
                self.assertTrue(ch.time_link_action(cmd))
            drain()
            yield from verify("AS-C03")
            self.assertFalse(g.timing_calibration.confirmed or g.timing_calibration.playing)
            for beat in (6, 1, 4):
                self.assertTrue(ch.timing_action(("plan_beat", beat)))
            self.assertTrue(ch.timing_action("blue"))
            for _ in range(8):
                self.assertTrue(ch.timing_action("step"))
            drain()
            yield from verify("AS-C04")
            self.assertTrue(g.timing_calibration.can_transfer)
            self.assertFalse(g.has_item(LAST_RECORD))
            self.assertTrue(ch.timing_action("transfer"))
            drain()
            self.assertTrue(ch.time_link_action("receive"))
            drain()
            yield from verify("AS-C05")
            for item in (LAST_RECORD, FUTURE_REPLY):
                self.assertEqual(g.inventory.count(item), 1)
            self.assertIsNone(g.echo_branch)
            interact("c_terminal", "continue")
            drain()
            yield from verify("AS-C06")
            final = ch.final
            with patch.object(saves, "_write_slot") as write:
                self.assertTrue(final.coordinate_action("back"))
                interact("c_terminal", "continue")
                yield []
                write.assert_not_called()

            def submit(code):
                for i, digit in enumerate(code):
                    for _ in range((int(digit) - int(g.world_coordinates.coordinate[i])) % 10):
                        self.assertTrue(final.coordinate_action((i, 1)))
                self.assertTrue(final.coordinate_action("submit"))
                drain()

            if enabled:
                original = path.read_bytes()
                submit("101")
                self.assertIn("one_hundred_one", d["ending_manager"].unlocked())
                self.assertEqual(path.read_bytes(), original)
                action(("load", 1))
                yield []
            submit("000")
            yield from verify("AS-C07")
            self.assertEqual(g.world_coordinates.submitted_coordinate, "000")
            self.assertFalse(g.has_item("d_palm"))
            for obj in ("d_diary", "d_mirror", "d_clock"):
                interact(obj, "back")
            interact("d_photo", "flip")
            drain()
            f.click("ok")
            interact("d_door", "operate")
            drain()
            self.assertTrue(final.update_silence(3))
            drain()
            ending = "world_zero"

        self.assertIn(ending, d["ending_manager"].unlocked())
        self.assertFalse(g.egg_save_locked)
        if enabled:
            self.assertNotEqual(json.loads(path.read_bytes())["current_scene"], g.current_scene)
        else:
            self.assertFalse(path.exists())

    def test_notice_clock_and_session(self):
        r = eggs.MainLoopTests()
        self.addCleanup(r.doCleanups)

        def frames(d):
            yield []
            c = d["save_controller"]
            story = d["story_manager"]
            ui = d["game_ui"]
            screen = d["screen"]
            r.addCleanup(saves.get_save_path(3).unlink, missing_ok=True)
            d["settings_controller"].autosave_enabled = True
            d["handle_save_action"](("new", 1))
            with patch.object(pygame.time, "get_ticks", return_value=100) as clock:
                d["skip_current_dialogue"]()
                self.assertEqual(c.notice_lines(), ("自動存檔完成", "存檔 1"))
                yield []
                if self.capture:
                    self.capture("notice-success", d["screen"])
                clock.return_value = 2099
                self.assertFalse(c.autosave_active_slot((800, 600)))
                self.assertIsNotNone(c.notice_lines())
                yield []
                clock.return_value = 2100
                yield []
                self.assertIsNone(c.notice_lines())
                if self.capture:
                    self.capture("notice-expired", d["screen"])
            d["handle_save_action"](("new", 3))
            d["skip_current_dialogue"]()
            self.assertEqual(c.notice_lines(), ("自動存檔完成", "存檔 3"))
            with patch.object(d["audio"], "play_sfx") as play:
                for hud in (True, False):
                    rect = ui.draw_autosave_notice(screen.copy(), c.notice_lines(), hud)
                    self.assertTrue(screen.get_rect().contains(rect))
                    self.assertFalse(rect.colliderect(ui.get_settings_button_rect(screen)))
                    self.assertFalse(rect.colliderect(ui.get_hud_sound_button_rect(screen)))
                    if hud:
                        self.assertFalse(rect.colliderect(ui.get_sidebar_rect(screen)))
                        self.assertLessEqual(rect.bottom, 44)
                play.assert_not_called()
            yield r.key(pygame.K_a)
            self.assertEqual(d["game"].game_state, DIALOGUE)
            self.assertIsNotNone(c.notice_lines())
            story.start_scene_14()
            with patch.object(saves, "_write_slot", side_effect=OSError), self.assertLogs(level="WARNING"):
                d["skip_current_dialogue"]()
            self.assertEqual(c.notice_lines(), ("自動存檔失敗", "請手動存檔"))
            for change in (d["start_new_game"], lambda: d["jump_to_gm_stage"]("ch1_intro"),
                           lambda: d["apply_developer_preset"]("chapter1_space_a"),
                           d["start_chapter2_demo"]):
                d["handle_save_action"](("new", 1))
                d["skip_current_dialogue"]()
                self.assertIsNotNone(c.notice_lines())
                change()
                self.assertIsNone(c.notice_lines())
            self.assertFalse(c.autosave_active_slot((800, 600)))
            self.assertIsNone(c.notice_lines())

        r.run_loop(frames)
