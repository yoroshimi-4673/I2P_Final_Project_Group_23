"""VFX-01 integration contracts. All fixture saves are redirected by the existing harness."""
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.save_controller import SaveController
from game_states import DIALOGUE, SPACE, PARKOUR, COUNTING, ZERO_SILENCE, TIMING_CALIBRATION
from managers.audio_events import AudioEvents
from managers.ending_manager import ENDINGS
from test import test_chapter2_flow as flow, test_egg_integration as eggs
from ui.scene_effects import CG, CG_ROOT, Clip, SceneEffects, illustration

ROOT = Path(__file__).resolve().parents[1]


class VisualTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.f = f = flow.Chapter2FlowTests()
        f.screen = pygame.display.set_mode((800, 600))
        f.setUp()
        self.g = f.game
        self.v = SceneEffects(f.game_ui.load_image)
        f.story.room_effect = self.v.travel

    def test_png_sequences(self):
        paths = set()
        for key, last, duration in (("room", 12, 420), ("door", 16, 640), ("clear", 24, 960),
                                    ("item", 24, 640), ("echo", 36, 1440)):
            clip = Clip(key)
            self.assertEqual(clip.duration, duration)
            for index in range(last + 1):
                with self.subTest(clip=key, i=index):
                    clip.elapsed = duration * index / last
                    self.assertEqual(clip.index, index)
                    path = ROOT / clip.path
                    paths.add(path)
                    with path.open("rb") as stream:
                        self.assertEqual(struct.unpack(">IIBB", stream.read(26)[16:]), (800, 600, 8, 6))
                    image = pygame.image.load(str(path))
                    if index in (0, last):
                        self.assertFalse(image.get_bounding_rect())
                    if index == last // 2:
                        self.assertTrue(image.get_bounding_rect())
                    if index:
                        clip.elapsed -= .001
                        self.assertEqual(clip.index, index - 1)
        self.assertEqual(len(paths), 92)
        self.v.play("echo")
        self.v.update(.72)
        self.assertEqual(self.v.accent.index, 18)
        self.v.update(.721)
        self.assertIsNone(self.v.accent)

    def test_cut_and_cancel(self):
        for warm, half, index in ((False, .21, 6), (True, .32, 8)):
            switch = Mock()
            self.v.travel(switch, warm)
            self.v.update(half - .001)
            self.assertTrue(self.v.blocked)
            switch.assert_not_called()
            self.v.update(.001)
            self.assertEqual(self.v.cover.index, index)
            switch.assert_called_once()
            self.v.update(half)
            self.assertFalse(self.v.blocked)
            switch.assert_called_once()
            self.v.travel(switch, warm)
            self.v.clear()
            self.v.update(1)
            switch.assert_called_once()
        self.v.travel(switch)
        self.v.update(2)
        self.assertEqual(switch.call_count, 2)

    def test_cg_script_and_endings(self):
        f = self.f
        expected = {}
        config = ROOT / CG_ROOT
        script = json.loads((ROOT / "data/dialogue.json").read_text(encoding="utf8"))
        rows = [s.split("|")[1:4] for s in (config / "CG對照表.md").read_text(encoding="utf8").splitlines()
                if s.endswith(".png|")]
        self.assertEqual(len(rows), 14)
        for scene, span, art in rows:
            first, last = map(int, span.split("–"))
            self.assertTrue(1 <= first <= last <= len(script[scene]))
            for i in range(first - 1, last):
                expected[scene, i] = CG_ROOT + art
        self.assertEqual(len(set(expected.values())), 10)
        self.assertEqual(set(CG), {s for s, _, _ in rows})
        from story.chapter4_story import C_TIME_REPLY, C_RECEIVED
        draw = flow.home_function("draw_dialogue_background", dict(
            C_TIME_REPLY=C_TIME_REPLY, C_RECEIVED=C_RECEIVED,
            game=self.g, dialogue_controller=f.dialogue, game_ui=f.game_ui, pygame=pygame))
        for scene in CG:
            f.dialogue.start(scene, script[scene])
            for i in range(len(script[scene])):
                f.dialogue.current_index = i
                art = expected.get((scene, i))
                with self.subTest(scene=scene, line=i + 1):
                    self.assertEqual(illustration(f.dialogue), art)
                    if art:
                        with patch.object(f.game_ui, "draw_background_asset") as bg:
                            draw(f.screen, (-1, -1))
                            bg.assert_called_once_with(f.screen, art)
                    if script[scene][i].get("blackout"):
                        draw(f.screen, (-1, -1))
                        self.assertEqual(f.screen.get_at((0, 0))[:3], (0, 0, 0))
        for path in set(expected.values()):
            self.assertIsNotNone(f.game_ui.load_image(path))
        names = dict(tomorrow="A3_明天見", first_day="B2_陪伴日記", one_hundred_one="C2_十四歲的刻度",
                     world_zero="D1_門外的聲音", bad_end_01="壞結局_數完了", water_world="木筏出海與結局背景")
        self.assertEqual({k: Path(v["art"]).stem for k, v in ENDINGS.items()}, names)

    def test_blends_and_timed_modes(self):
        f, v, g = self.f, self.v, self.g
        def draw():
            v.draw(f.screen, g, f.dialogue, f.interaction)
        g.enter_space("A")
        draw()
        f.open("wardrobe_rift")
        draw()
        self.assertEqual(v.duration, 160)
        f.ui.close()
        g.game_state = DIALOGUE
        f.dialogue.start("good_end_01", [{"text": "a"}] * 10)
        draw()
        self.assertEqual(v.duration, 250)
        f.dialogue.current_index = 5
        draw()
        self.assertEqual(v.duration, 440)
        v.update(.2)
        source = v.source
        f.dialogue.current_index += 1
        draw()
        self.assertIs(v.source, source)
        f.dialogue.current_index = 8
        draw()
        self.assertIsNot(v.source, source)
        v.update(.44)
        self.assertIsNone(v.source)
        for state in (PARKOUR, COUNTING, ZERO_SILENCE, TIMING_CALIBRATION):
            g.game_state = state
            v.play("item")
            draw()
            self.assertIsNone(v.accent)
            self.assertIsNone(v.previous)
        g.enter_space("D1")
        g.collapse.start(15)
        f.open("d1_cabinet")
        f.click("enter")
        self.assertEqual(g.current_space, "D2")
        self.assertFalse(v.blocked)

    def test_feedback_edges(self):
        f, g, v = self.f, self.g, self.v
        events = AudioEvents(g, f.dialogue, f.ui, f.puzzle, SaveController(game=g), f.interaction,
                             feedback=v.play)
        def observe():
            events.observe("game", None, (None,))
        observe()
        g.add_item("photo_1")
        observe()
        self.assertEqual(v.accent.duration, 640)
        g.solve_puzzle("t0_diary_restore")
        g.add_item("present_fragment")
        observe()
        self.assertEqual(v.accent.duration, 960)
        clear = v.accent
        observe()
        self.assertIs(v.accent, clear)
        self.assertEqual(events.pending, ["ui_item_get", "ui_puzzle_clear"])
        for scene in ("scene_21_b_imprinted", "scene_22_c_merge"):
            g.current_scene, g.game_state = scene, DIALOGUE
            events.pending.clear()
            observe()
            observe()
            self.assertEqual(events.pending, ["ui_puzzle_clear"])
        v.clear()
        events.reset()
        observe()
        self.assertIsNone(v.accent)
        self.assertFalse(events.pending)

    def test_door_and_room(self):
        f, g, v = self.f, self.g, self.v
        g.enter_space("A")
        f.open("wardrobe_rift")
        f.click("enter")
        self.assertEqual(g.current_space, "A")
        v.update(.21)
        self.assertEqual(g.current_space, "B")
        self.assertEqual(f.interaction.pending_entry_rift, "wardrobe_rift")
        v.update(.21)
        g.enter_space("D3")
        f.open("d_white_door")
        f.click("back")
        self.assertFalse(v.blocked)
        g.chapter3_mechanisms.tap_open = True
        f.open("d_white_door")
        f.click("operate")
        self.assertEqual(v.cover.name, "door")
        self.assertEqual(g.current_space, "D3")
        v.update(.32)
        self.assertEqual(g.current_scene, "scene_17")
        self.assertIsNone(g.current_space)

    def test_main_loop_input_and_reset(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        def frames(d):
            yield []
            d["clock"] = Mock(tick=Mock(return_value=35))
            d["apply_developer_preset"]("chapter1_space_a")
            yield []
            yield []
            d["interaction_controller"].open_object("wardrobe_rift")
            yield []
            yield runner.click(runner.last["interaction_buttons"]["enter"])
            self.assertTrue(d["vfx"].blocked)
            for _ in range(4):
                yield runner.key(pygame.K_ESCAPE)
                self.assertIsNone(d["ui_overlay"])
                self.assertEqual(d["game"].current_space, "A")
            yield []
            self.assertEqual(d["game"].current_space, "B")
            yield []  # Placement runs after polling events in the midpoint frame.
            self.assertEqual(d["last_player_space"], "B")
            d["apply_developer_preset"]("chapter3_d3_ready")
            self.assertFalse(d["vfx"].blocked)
            self.assertIsNone(d["vfx"].previous)
            yield []
        runner.run_loop(frames)

    def test_echo_pulse_boundaries(self):
        sounds = []
        self.v.play("echo")
        for dt, count in ((.169, 0), (.001, 1), (.389, 1), (.001, 2), (.881, 2)):
            self.v.update(dt, sounds.append)
            self.assertEqual(sounds, ["c4_beat_window"] * count)
        self.assertIsNone(self.v.accent)
        self.v.play("echo")
        self.v.update(2, sounds.append)
        self.assertEqual(sounds, ["c4_beat_window"] * 4)

    def test_timing_keyboard_mouse_and_echo(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)

        def frames(d):
            yield []
            d["clock"] = Mock(tick=Mock(return_value=40))
            d["apply_developer_preset"]("chapter4_c_timing")
            yield []
            yield []
            t = d["game"].timing_calibration
            sound = d["audio"].play_sfx = Mock()
            yield runner.key(pygame.K_RETURN)
            self.assertEqual(t.origin, 1)
            for _ in range(26):
                yield []
            self.assertEqual(t.delivered, [3])
            for _ in range(3):
                yield runner.key(pygame.K_RIGHT)
            yield runner.key(pygame.K_RETURN)
            self.assertEqual(t.origin, 4)
            for _ in range(26):
                yield []
            yield runner.click(pygame.Rect(489, 305, 76, 88))
            self.assertEqual(t.origin, 6)
            for _ in range(26):
                yield []
            self.assertEqual(d["game"].current_scene, "scene_22_c_timing_confirmed")
            self.assertEqual(d["vfx"].accent.name, "echo")
            for _ in range(38):
                yield []
            self.assertIsNone(d["vfx"].accent)
            self.assertFalse(t.can_transfer)
            cues = [c.args[0] for c in sound.call_args_list if c.args[0].startswith("SFX_c4_")]
            self.assertEqual(cues, ["SFX_c4_signal_send", "SFX_c4_signal_receive"] * 3
                             + ["SFX_c4_beat_window"] * 2)
            d["story_manager"].finish_dialogue_action()
            yield []
            yield runner.click(pygame.Rect(252, 451, 296, 60))
            self.assertTrue(t.transferred)
            self.assertEqual(sum(c.args[0] == "SFX_c4_link_delivered" for c in sound.call_args_list), 1)
        runner.run_loop(frames)

    def test_walking_prompt_only_blends_label(self):
        f, v, g = self.f, self.v, self.g
        g.enter_space("A")
        for key, ms, expected in ((None, 0, 0), ("bed", 0, 0), ("bed", 80, 128),
                                  ("bed", 80, 255), (None, 0, 255), (None, 80, 127), (None, 80, 0)):
            v.update(ms / 1000)
            f.screen.fill("black")
            x = 100 + expected
            f.screen.set_at((x, 150), "red")
            if key:
                label = pygame.Surface((20, 10), pygame.SRCALPHA)
                label.fill("white")
                v.draw_prompt(f.screen, key, label, (10, 10))
            else:
                v.draw_prompt(f.screen)
            v.draw(f.screen, g, f.dialogue, f.interaction)
            self.assertIsNone(v.source)
            self.assertEqual(f.screen.get_at((x, 150))[:3], (255, 0, 0))
            self.assertAlmostEqual(f.screen.get_at((10, 10)).r, expected, delta=1)
