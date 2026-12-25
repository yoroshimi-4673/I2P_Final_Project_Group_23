from pathlib import Path
from shutil import rmtree
from tempfile import gettempdir
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

import pygame

from managers import save_manager
from managers.audio_manager import AudioManager
from test import test_chapter2_flow as flow
from ui.game_ui import D2_POWER_FRAMES


class MachineRoomAnimation(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        pygame.font.init()
        self.addCleanup(pygame.quit)
        self.f = flow.Chapter2FlowTests()
        self.screen = self.f.screen = pygame.display.set_mode((800, 600))
        self.f.setUp()
        self.f.story.start_scene_16()
        self.f.finish()
        self.ui, self.game = self.f.game_ui, self.f.game
        self.game.enter_space("D2")
        self.game.chapter3_mechanisms.tap_open = True
        self.ui.update_d2_wheel(self.game, 0)

    def frame(self, dt, expected):
        self.ui.update_d2_wheel(self.game, dt)
        with patch.object(self.ui, "draw_background_asset", wraps=self.ui.draw_background_asset) as draw:
            objects = self.ui.draw_space(self.screen, self.game, (-1, -1))
            draw.assert_called_once_with(self.screen, D2_POWER_FRAMES[expected])
        self.ui.draw_interaction_markers(self.screen, self.game, objects)
        return objects

    def test_order_cache_and_wrap(self):
        self.assertEqual(len(D2_POWER_FRAMES), 24)
        for i, path in enumerate(D2_POWER_FRAMES):
            with self.subTest(frame=i):
                self.assertEqual(path, f"assets/素材庫/第三章/物件/水車旋轉/機房背景序列/D2_power_{i:02}.png")
                image = self.ui.load_image(path)
                self.assertEqual(image.get_size(), (800, 600))
                self.frame(1/24 if i else 0, i)
                self.assertIs(self.ui.load_image(path), image)
        self.frame(1/24, 0)

    def test_delta_overlays_and_ambience(self):
        mixer = Mock()
        mixer.Channel.side_effect = lambda i: Mock(get_busy=Mock(return_value=False))
        audio = AudioManager(mixer)
        audio.sync(self.game)
        self.assertEqual(list(audio.ambient.values()), ["SFX_ch3_d2_machine"])
        channel = audio.channels[next(iter(audio.ambient))]
        channel.play.reset_mock()
        objects = self.frame(0, 0)
        self.f.ui.open_chapter_mechanism("d_wheel")
        for dt, index in ((.016, 0), (.026, 1), (.208, 6), (0, 6), (2.5, 18), (.25, 0)):
            with self.subTest(dt=dt):
                self.assertEqual(self.frame(dt, index), objects)
                self.assertTrue(self.f.ui.draw(self.screen, (-1, -1)))
                audio.sync(self.game)
        channel.play.assert_not_called()

    def test_power_and_room_isolation(self):
        m = self.game.chapter3_mechanisms
        for drained in (False, True):
            m.tank_drained = drained
            self.frame(.5, 12)
            m.drain_open = True
            self.ui.update_d2_wheel(self.game, .1)
            self.assertIsNone(self.ui.d2_phase)
            bg = self.f.layout["spaces"]["D2"]["background"]
            with patch.object(self.ui, "draw_background_asset", return_value=True) as draw:
                self.ui.draw_space(self.screen, self.game, (-1, -1))
                draw.assert_called_once_with(self.screen, self.ui.get_space_background_asset(self.game, bg))
            m.drain_open = False
            self.frame(.4, 0)
        for room in ("D1", "D3", "E2_PAST", None):
            self.frame(.5, 12)
            self.game.current_space = room
            self.ui.update_d2_wheel(self.game, .5)
            self.assertIsNone(self.ui.d2_phase)
            self.game.current_space = "D2"
            self.frame(.5, 0)

    def test_missing_frame_uses_static_variant(self):
        with patch.dict(self.ui.image_cache, {D2_POWER_FRAMES[0]: None}), patch.object(
                self.ui, "draw_background_asset", wraps=self.ui.draw_background_asset) as draw:
            self.ui.draw_space(self.screen, self.game, (-1, -1))
            self.assertEqual(draw.call_args.args[1],
                             self.f.layout["spaces"]["D2"]["background"]["variants"]["d_power_ready"])
        self.frame(.25, 6)

    def test_slot_restores_power_not_animation(self):
        folder = Path(gettempdir()) / f"d2-{uuid4().hex}"
        folder.mkdir()
        self.addCleanup(rmtree, folder)
        with patch.object(save_manager, "SAVE_DIR", folder):
            self.frame(.5, 12)
            save_manager.save_game(self.game, 1)
            self.assertNotIn("d2_phase", save_manager.get_save_path(1).read_text(encoding="utf8"))
            self.game.chapter3_mechanisms.tap_open = False
            self.assertTrue(save_manager.load_game(self.game, 1))
            self.assertTrue(self.game.chapter3_mechanisms.powered)
            self.ui.update_d2_wheel(None, 0)
            self.frame(.1, 0)
