"""Run the real main loop against isolated slots, including actual restore and continuation."""
import json
import unittest
from unittest.mock import Mock, patch

import pygame

from game_states import CHOICE, COUNTING, DIALOGUE, GAME_OVER, SPACE, SUCCESS
from managers import save_manager as saves
from story.chapter4_story import INTRO, B_INTRO, C_INTRO
from test import test_chapter2_flow as flow, test_egg_integration as eggs


class Checkpoints(unittest.TestCase):
    capture = None

    def test_checkpoint_restore(self):
        self.run_route(True)

    def test_disabled_route(self):
        self.run_route(False)

    def test_pending_cancellation(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)

        def frames(d):
            yield []
            settings = d["settings_controller"]
            runner.addCleanup(settings.path.unlink, missing_ok=True)
            c, g, story = d["save_controller"], d["game"], d["story_manager"]
            action = d["handle_save_action"]
            action(("new", 1))
            settings.toggle_autosave()
            saves.save_game(g, 1)
            original = saves.get_save_path(1).read_bytes()
            for reason in ("disable", "leave", "trial", "slot", "load", "menu"):
                g.chapter3_trial = False
                c.active_save_slot = 1
                story.finish_chapter2()
                story.start_chapter3()
                d["skip_current_dialogue"]()
                d["skip_current_dialogue"]()
                self.assertEqual(c.pending_checkpoint_id, "AS-05")
                if reason == "disable":
                    settings.toggle_autosave()
                elif reason == "leave":
                    g.enter_space("D2")
                elif reason == "trial":
                    g.chapter3_trial = True
                elif reason == "slot":
                    c.active_save_slot = 2
                elif reason == "load":
                    action(("load", 1))
                else:
                    action(("menu", None))
                with patch.object(saves, "_write_slot") as write:
                    yield []
                    self.assertIsNone(c.pending_checkpoint_id)
                    if not settings.autosave_enabled:
                        settings.toggle_autosave()
                    yield []
                    write.assert_not_called()
                self.assertEqual(saves.get_save_path(1).read_bytes(), original)

        runner.run_loop(frames)

    def run_route(self, enabled):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        runner.run_loop(lambda d: self.route(d, runner, enabled))

    def route(self, d, runner, enabled):
        yield []
        f = flow.Chapter2FlowTests()
        for name in ("game", "screen", "game_ui", "objects", "puzzles", "dialogues"):
            setattr(f, name, d[name])
        f.layout = d["ui_layout"]
        f.story = story = d["story_manager"]
        # Scripted clicks below can span several rooms between two event polls.
        def advance_room(change, warm):
            vfx = d["vfx"]
            vfx.travel(change, warm)
            self.assertTrue(vfx.blocked)
            vfx.update(.640 if warm else .420)
            self.assertFalse(vfx.blocked)
        story.room_effect = advance_room
        f.ui = d["interaction_ui"]
        f.interaction = d["interaction_controller"]
        f.manager = d["puzzle_manager"]
        f.puzzle = d["puzzle_controller"]
        f.dialogue = d["dialogue_controller"]
        f.dialogue.start = Mock(wraps=f.dialogue.start)
        f.puzzle._scramble_t7 = Mock(wraps=f.puzzle._scramble_t7)
        f.advance = d["advance_current_dialogue"]
        f.finish = f.read_current_dialogue
        g, c = f.game, d["save_controller"]
        settings = d["settings_controller"]
        settings.autosave_enabled = enabled
        action = d["handle_save_action"]
        path = saves.get_save_path(2)
        for slot in (2, 3):
            runner.addCleanup(saves.get_save_path(slot).unlink, missing_ok=True)
        for slot in (1, 3):
            saves.save_game(g, slot)
        others = [saves.get_save_path(i).read_bytes() for i in (1, 3)]

        def load(raw):
            with patch.object(saves, "_write_slot") as write:
                action(("load", 2))
                self.assertIsNone(c.mode)
                self.assertEqual(d["ui_screen"], d["UI_GAME"])
                self.assertIsNone(d["ui_overlay"])
                yield []
                yield []
                write.assert_not_called()
                self.assertEqual(path.read_bytes(), raw)

        def verify(n):
            yield []
            key = f"AS-{n:02}"
            result = c.last_autosave_result
            self.assertEqual((result.checkpoint_id, result.slot), (key, 2))
            self.assertEqual(result.status, "saved" if enabled else "inactive", result)
            self.assertEqual(c.active_save_slot, 2)
            self.assertEqual([saves.get_save_path(i).read_bytes() for i in (1, 3)], others)
            if not enabled:
                self.assertFalse(path.exists())
                return
            raw = path.read_bytes()
            data = json.loads(raw)
            self.assertEqual(saves.get_save_slot_info(2)["status"], "DATA")
            self.assertEqual(data["session"]["checkpoint_id"], key)
            self.assertFalse(c.autosave_active_slot((800, 600)))
            self.assertEqual(c.last_autosave_result.status, "duplicate")
            fields = ("game_state", "current_scene", "current_space", "inventory", "discovered_items",
                      "knowledge", "chapter", "solved_puzzles", "scene13_anchor_slots")
            expected = data
            if n in (4, 8):
                from copy import deepcopy
                self.assertEqual((data["game_state"], data["current_scene"]), (SUCCESS, f"chapter_{data['chapter']}_end"))
                expected = {field: deepcopy(getattr(g, field)) for field in fields}
                self.assertEqual(expected["game_state"], DIALOGUE)
            yield from load(raw)
            for field in fields:
                self.assertEqual(getattr(g, field), expected[field], (key, field))
            if n in (2, 3, 5):
                self.assertEqual(data["session"]["player_viewport_size"], [524, 393])
                player = d["player"]
                self.assertEqual((*player.rect.topleft, player.direction),
                                 tuple(data["player"][k] for k in ("x", "y", "direction")))
            else:
                self.assertNotIn("player_viewport_size", data["session"])
                self.assertTrue(all(v is None for v in data["player"].values()))
            if n in (1, 6, 7):
                self.assertEqual(g.game_state, CHOICE)
                self.assertEqual([o["id"] for o in d["choice_controller"].options], list("ABC"))
            if self.capture:
                self.capture(n, f.screen)

        def choose(key):
            d["handle_choice_key"](runner.key(getattr(pygame, "K_" + key.lower()))[0])
            f.finish()

        action(("new", 2))
        yield []
        self.assertFalse(path.exists())
        f.finish()
        yield from verify(1)
        self.assertEqual(g.current_scene, "scene_04_choice")
        if enabled:
            original = path.read_bytes()
            with patch.object(saves, "_write_slot") as write:
                yield [pygame.event.Event(pygame.WINDOWMINIMIZED)]
                yield [pygame.event.Event(pygame.WINDOWRESTORED)]
                d["ui_overlay"] = "settings"
                yield []
                yield runner.click(runner.last["settings_buttons"]["codex"])
                yield runner.key(pygame.K_ESCAPE)
                yield runner.key(pygame.K_ESCAPE)
                yield [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, repeat=True)]
                write.assert_not_called()
            for key in "BC":
                choose(key)
                self.assertEqual(g.current_space, key)
                yield from load(original)
        choose("A")
        self.assertEqual(g.current_space, "A")
        yield []
        for obj in ("wardrobe_rift", "ceiling_rift"):
            f.open(obj)
            f.click("enter")
            yield []
        f.enter_chapter2_from_chapter1_exit()
        yield from verify(2)
        self.assertTrue(story.chapter2_entry_playing)
        self.assertEqual(g.game_state, SPACE)

        class Ready(Exception):
            pass

        def until_anchor():
            if f.dialogue.dialogue_id == "scene_13_terminal":
                self.assertTrue(g.anchor_fragments_are_placed())
                self.assertEqual(c.last_autosave_result.checkpoint_id, "AS-02")
                d["map_manager"].place_player(d["player"], "CH2_CORRIDOR", d["vp_surface"],
                                              entry_object_id="ch2_terminal")
                f.read_current_dialogue()
                raise Ready
            f.read_current_dialogue()

        f.finish = until_anchor
        with self.assertRaises(Ready):
            f.play_chapter2_to_anchor()
        f.finish = f.read_current_dialogue
        yield from verify(3)
        self.assertTrue(g.anchor_fragments_are_placed())
        self.assertEqual(f.ui.mode, "multi_input")
        if enabled:
            original = path.read_bytes()
            for stage in ("middle", "near", "consumed"):
                f.puzzle.multi_input = {"past": "4", "present": "7", "future": "13"}
                f.interaction.submit_puzzle()
                self.assertEqual(f.manager.get_failure_stage("anchor_age_verification"), stage)
            f.click("ack_failure")
            yield []
            self.assertEqual(g.game_state, GAME_OVER)
            self.assertEqual(path.read_bytes(), original)
            yield from load(original)
            self.assertEqual(f.manager.get_failure_stage("anchor_age_verification"), "far")
        for field, value in (("past", "4"), ("present", "7"), ("future", "14")):
            f.click("field:" + field)
            for digit in value:
                f.click(digit)
        f.click("submit")
        f.finish()
        self.assertTrue(g.has_event("anchor_verified"))
        f.open("door_d")
        f.click("enter")
        self.assertEqual(g.current_scene, "scene_14")
        self.assertEqual(c.last_autosave_result.checkpoint_id, "AS-03")
        f.finish()
        yield from verify(4)
        self.assertEqual((g.game_state, g.current_scene), (DIALOGUE, "scene_15"))
        self.assertTrue(g.has_event("chapter_2_completed"))
        f.finish()
        yield []
        self.assertEqual(g.current_scene, "scene_16")
        self.assertEqual(c.last_autosave_result.checkpoint_id, "AS-04")
        f.finish()
        yield from verify(5)
        self.assertEqual((g.game_state, g.current_space), (SPACE, "D1"))
        self.assertTrue(g.has_event("palm_evidence"))
        self.assertFalse(g.has_item("d_palm"))
        self.assertFalse(g.has_item("d_handle") or g.chapter3_mechanisms.powered)
        self.assertEqual((g.collapse.remaining, g.collapse.paused), (36, True))
        for obj, control in (
            ("d1_bed", "enter"), ("d_valve", "operate"), ("d3_valve_rift", "enter"),
            ("d_tank", "operate"), ("d2_cabinet", "enter"), ("d_sink", "operate"),
            ("d_sink", "operate"), ("d1_bed", "enter"), ("d_valve", "operate"),
            ("d_white_door", "operate"),
        ):
            f.open(obj)
            f.click(control)
        self.assertTrue(g.has_event("d_white_door_opened"))
        f.finish()
        f.click("present")
        f.finish()
        f.click("present")
        f.finish()
        f.finish()
        yield from verify(6)
        self.assertEqual(g.chapter3_retry["scene"], "scene_18_choice")
        original = path.read_bytes() if enabled else None
        with patch.object(saves, "_write_slot") as write:
            choose("C")
            yield []
            self.assertEqual(g.current_scene, "chapter_3_bad_end_pending")
            self.assertIn("bad_end_01", d["ending_manager"].unlocked())
            d["retry_chapter3"]()
            yield []
            self.assertEqual(g.current_scene, "scene_18_choice")
            write.assert_not_called()
        if enabled:
            self.assertEqual(path.read_bytes(), original)
        else:
            self.assertFalse(path.exists())
        choose("B")
        self.assertEqual(g.game_state, COUNTING)
        if enabled:
            yield from load(original)
        else:
            d["retry_chapter3"]()
        choose("A")
        for amount in (1, 2, 2, 2):
            self.assertTrue(g.counting.submit(amount))
            story.chapter3.update_counting(10, roll=lambda lo, hi: 2)
        f.finish()
        yield from verify(7)
        self.assertEqual(g.counting.phase, "final")
        self.assertIsNone(g.chapter4_route)
        original = path.read_bytes() if enabled else None
        for key, scene in (("A", INTRO), ("B", B_INTRO), ("C", C_INTRO)):
            if key != "A":
                if not enabled:
                    break
                path.write_bytes(original)
                yield from load(original)
            choose(key)
            yield from verify(8)
            self.assertEqual((g.game_state, g.chapter4_route), (DIALOGUE, key))
            self.assertEqual(g.current_scene, scene)
