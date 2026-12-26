import json
import os
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4
from shutil import rmtree
import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.settings_controller import SettingsController
from managers import save_manager
from managers.audio_manager import AudioManager, BGM, ROOT, TRACKS
from managers.game_manager import GameManager
from test import test_egg_integration as eggs


class AudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(gettempdir()) / f"audio-{uuid4().hex}"
        self.tmp.mkdir()
        self.addCleanup(rmtree, self.tmp)
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.tmp)}))
        self.enterContext(patch.object(save_manager, "SAVE_DIR", self.tmp))
        self.game = GameManager()
        self.mixer = Mock()
        self.mixer.Channel.side_effect = lambda i: Mock(get_busy=Mock(return_value=False))
        self.audio = AudioManager(self.mixer)
        self.music = self.mixer.music

    def check(self, number, **context):
        self.audio.sync(self.game, **context)
        self.audio.update(.61)
        self.assertEqual(self.audio.current, BGM.get(number))

    def test_menu_intro_and_chapters(self):
        self.check(1, menu=True)
        self.check(2)
        for scene, number in (
            ("chapter_1_end", 2), ("scene_14", 3), ("scene_15", 7),
            ("scene_17", 8), ("scene_18_choice", 8), ("chapter_3_count", 9),
            ("scene_19_choice", 9), ("scene_18_c", None), ("chapter_3_bad_end_pending", None),
            ("scene_20_a", 10), ("scene_21_b_board", 11), ("chapter_4_a_run", 12),
            ("scene_21_a_echo_page", 12), ("echo_home", 13), ("scene_25_d", 14),
        ):
            self.game.current_scene = scene
            self.check(number)
        self.game.game_state = "game_over"
        self.check(None)

    def test_rooms(self):
        self.game.chapter = 2
        for number, rooms in {
            3: "CH2_CORRIDOR", 4: "T3 E2_PAST", 5: "T0 E2_NOW", 6: "T7 E2_FUTURE",
            8: "D1 D2 D3", 10: "C4_LAB", 11: "C4_WARD",
            13: "E2_HALL E3_WARD E3_MACHINE E3_HALL E4_LAB", 14: "C4_ZERO",
        }.items():
            for room in rooms.split():
                self.game.enter_space(room)
                self.check(number)

    def test_eggs_and_demo(self):
        self.game.enter_space("CH2_RETRO")
        self.check(19)
        self.game.complete_event("retro_pixel_found")
        self.game.enter_space("CH2_RETRO_CREDITS")
        self.check(19)
        self.music.play.assert_called_once_with(-1)
        self.game.enter_space("D3")
        self.check(20, race=True)
        self.check(8)
        self.game.enter_space("CH2_CORRIDOR")
        self.check(22, basketball=True)
        self.check(3)
        self.game.demo_mode = True
        self.check(3, basketball=True, race=True)
        self.game.enter_space("CH2_RETRO")
        self.assertEqual(self.game.current_space, "CH2_CORRIDOR")
        self.game.demo_mode = False
        for scene in ("c3_water_ending", "water_world_end"):
            self.game.current_scene = scene
            self.check(21)
        self.music.play.assert_called_with(-1)

    def test_ending_once(self):
        self.music.get_busy.return_value = False
        for i, scene in enumerate(("good_end_01", "normal_end_first_day", "true_end_01", "hidden_end_01")):
            self.game.current_scene = scene
            self.check(15 + i)
            self.game.current_scene = f"chapter_4_{'abcd'[i]}_complete"
            for _ in range(5):
                self.check(15 + i)
            self.music.play.assert_called_with(0)
            self.assertEqual(self.music.play.call_count, i + 1)

    def test_fades_latest_target(self):
        a = self.audio
        a.set_bgm(BGM[1])
        a.update(.15)
        self.music.set_volume.assert_called_with(.09)
        a.update(.15)
        a.set_bgm(BGM[2])
        a.update(.15)
        self.music.set_volume.assert_called_with(.09)
        a.set_bgm(BGM[3])
        a.update(.15)
        self.music.stop.assert_called_once()
        self.music.set_volume.assert_called_with(0)
        self.assertEqual(a.current, BGM[3])
        a.update(.3)
        self.music.set_volume.assert_called_with(.18)
        self.assertEqual(self.music.load.call_count, 2)

    def test_channels_cache_volume(self):
        a = self.audio
        self.check(1, menu=True)
        a.set_ambience(["SFX_ch1_room_tone"])
        for _ in range(2):
            self.assertTrue(a.play_sfx("SFX_ui_select"))
        self.assertEqual(self.mixer.Sound.call_count, 2)
        self.assertTrue(a.play_voice("SFX_ui_select"))
        for volume in (100, 0, 50):
            a.set_volume(volume)
            self.music.set_volume.assert_called_with(.36 * volume / 100)
            for index, base in ((0, .24), (1, .27), (4, .58)):
                a.channels[index].set_volume.assert_called_with(base * volume / 100)
        a.set_muted(True)
        self.music.set_volume.assert_called_with(0)
        a.set_muted(False)
        self.music.set_volume.assert_called_with(.18)
        self.check(2)
        self.assertFalse(a.ambient)

    def test_focus(self):
        a = self.audio
        self.check(2)
        a.set_ambience(["SFX_ch1_room_tone"])
        a.set_focus(False)
        self.music.pause.assert_called_once()
        a.channels[1].pause.assert_called_once()
        self.assertFalse(a.play_sfx("SFX_ui_select"))
        a.set_focus(True)
        self.music.unpause.assert_called_once()
        a.set_focus(False)
        a.sync(self.game, menu=True)
        a.set_focus(True)
        self.check(1, menu=True)
        self.music.unpause.assert_called_once()

    def test_device_failure(self):
        self.mixer.get_init.return_value = None
        self.mixer.init.side_effect = pygame.error("device")
        with self.assertLogs(level="WARNING") as logs:
            a = AudioManager(self.mixer)
            for _ in range(3):
                a.sync(self.game)
                a.update(1)
            a.stop_all()
        self.assertEqual(len(logs.output), 1)
        self.music.play.assert_not_called()

    def test_bad_files(self):
        pointer = self.tmp / "pointer.mp3"
        pointer.write_text("version https://git-lfs.github.com/spec/v1")
        a = AudioManager(self.mixer, {**TRACKS, "pointer": dict(path=str(pointer), available=True)})
        self.music.load.side_effect = pygame.error("decode")
        with self.assertLogs(level="WARNING") as logs:
            for key in ("missing", "pointer", BGM[1]) * 2:
                a.set_bgm(key)
                a.update(1)
        self.assertEqual(len(logs.output), 3)
        self.music.play.assert_not_called()
        self.music.load.side_effect = None
        a.set_bgm(BGM[2])
        a.update(1)
        self.music.play.assert_called_once()

    def test_settings_and_slots(self):
        s = SettingsController()
        self.assertEqual(s.volume, 50)
        s.path.parent.mkdir()
        s.path.write_text('{"keep": 1}')
        s = SettingsController()
        s.volume = 75
        s.volume = 0
        s = SettingsController()
        self.assertEqual(s.volume, 0)
        s.volume = s.last_volume
        self.assertEqual(SettingsController().volume, 75)
        self.assertEqual(json.loads(s.path.read_text())["keep"], 1)
        for slot, room in enumerate(("T0", "T7"), 1):
            self.game.chapter = 2
            self.game.enter_space(room)
            self.game.current_scene = "scene_10_t0" if slot == 1 else "scene_11_t7"
            save_manager.save_game(self.game, slot)
        for slot in (1, 2):
            self.assertTrue(save_manager.load_game(self.game, slot))
            self.check(4 + slot)
            self.assertEqual(SettingsController().volume, 75)

    def test_real_decode_and_unicode(self):
        pygame.mixer.init()
        self.addCleanup(pygame.mixer.quit)
        self.assertEqual(set(BGM), set(range(1, 23)))
        for key, entry in TRACKS.items():
            path = ROOT / entry["path"]
            with self.subTest(key=key):
                self.assertGreater(pygame.mixer.Sound(str(path)).get_length(), 0)
                if entry["category"] == "bgm":
                    pygame.mixer.music.load(str(path))
                    pygame.mixer.music.play()
                    pygame.mixer.music.unload()
        path = self.tmp / "音樂" / "選單.mp3"
        path.parent.mkdir()
        path.write_bytes((ROOT / TRACKS[BGM[1]]["path"]).read_bytes())
        a = AudioManager(tracks={"中文": dict(path=str(path), available=True, loop=True)})
        a.set_bgm("中文")
        a.update(.3)
        self.assertTrue(pygame.mixer.music.get_busy())
        a.stop_all()

    def test_home_without_device(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        with (patch.object(pygame.mixer, "get_init", return_value=None),
              patch.object(pygame.mixer, "init", side_effect=pygame.error("device")),
              self.assertLogs(level="WARNING")):
            runner.run_loop(self.silent_frames)

    def silent_frames(self, d):
        yield []
        self.assertFalse(d["audio"].ready)
        d["start_new_game"]()
        yield []
        self.assertEqual(d["ui_screen"], d["UI_GAME"])
        d["apply_developer_preset"]("egg_retro_unsolved")
        yield []
        self.assertEqual(d["game"].current_space, "CH2_RETRO")

    def test_game_home(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        runner.run_loop(lambda d: self.frames(d, runner))

    def frames(self, d, runner):
        yield []
        a = d["audio"]
        self.assertEqual(a.current, BGM[1])
        self.assertTrue(pygame.mixer.music.get_busy())
        with patch.object(d["settings_controller"], "save_audio"):
            d["settings_controller"].volume = 75
            for expected in (0, 75):
                yield runner.click(runner.last["menu_buttons"]["sound"])
                self.assertEqual(a.volume, expected)
                self.assertEqual(a.current, BGM[1])
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            surface = pygame.Surface(size)
            buttons = d["game_ui"].draw_settings_overlay(surface, (0, 0), 50)
            slider = buttons["slider"]
            self.assertTrue(surface.get_rect().contains(slider))
            s = SettingsController()
            with patch.object(s, "save_audio"):
                self.assertEqual(s.handle_click(buttons, slider.center), "volume")
                s.update_volume(slider, slider.center)
                self.assertAlmostEqual(s.volume, 50, delta=1)
                s.stop_volume_drag()
        yield [pygame.event.Event(pygame.WINDOWMINIMIZED)]
        self.assertFalse(a.focused)
        yield [pygame.event.Event(pygame.WINDOWRESTORED)]
        self.assertTrue(a.focused)
        d["start_new_game"]()
        yield []
        self.assertEqual(a.target, BGM[2])
        for preset, number in (("chapter2_nailong", 5), ("chapter3_bridge", 7),
                               ("chapter3_d3_initial", 8), ("chapter3_count_start", 9)):
            d["apply_developer_preset"](preset)
            yield []
            self.assertTrue(d["gm_trial_mode"])
            self.assertEqual(a.target, BGM[number])
        f8 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F8)
        yield [f8]
        self.assertTrue(d["developer_controller"].is_open)
        self.assertEqual(a.target, BGM[9])
        yield [f8]
        d["start_chapter2_demo"]()
        yield []
        self.assertEqual(a.target, BGM[3])
        d["open_codex"]()
        yield []
        self.assertEqual(a.target, BGM[3])
        d["leave_chapter2_demo"]()
        yield []
        self.assertEqual(a.target, BGM[1])
