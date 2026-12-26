import unittest
from unittest.mock import Mock

import pygame

from managers.audio_manager import AudioManager, BGM, MENU_VOICE, MenuVoice, TRACKS
from managers.game_manager import GameManager
from test import test_chapter2_flow as flow, test_egg_integration as eggs
from ui.audio_preview import AudioPreview, MISSING
from ui.game_ui import GameUI


class PreviewTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((800, 600))
        self.audio = AudioManager()
        ui = GameUI(*(flow.load_data(key) for key in ("ui_layout", "levels", "objects")))
        self.view = AudioPreview(self.audio, ui)
        self.view.open()

    def test_catalog_and_play_all(self):
        a, v = self.audio, self.view
        self.assertEqual([len(g) for g in v.groups], [22, 43, 30, 5, 3])
        self.assertEqual(set(sum(v.groups[:4], [])), set(TRACKS))
        game = GameManager()
        game.enter_space("D1")
        game.chapter3_mechanisms.tap_open = True
        for key, entry in TRACKS.items():
            with self.subTest(key=key):
                v.action(key)
                a.sync(game)
                a.update(.3)
                if entry["category"] == "bgm":
                    self.assertEqual(a.current, key)
                    self.assertTrue(pygame.mixer.music.get_busy())
                elif entry["category"] == "ambience":
                    self.assertEqual(list(a.ambient.values()), [key])
                    self.assertTrue(a.channels[1].get_busy())
                else:
                    self.assertEqual(a.owners, {4: key})
                    self.assertGreater(a.cache[key].get_length(), 0)
                v.action("stop")
                self.assertFalse(pygame.mixer.music.get_busy() or pygame.mixer.get_busy())
        self.assertFalse(a.failed)
        for key in MISSING:
            self.assertFalse(a.available(key))
        v.action("back")
        a.sync(game)
        a.update(.3)
        self.assertEqual(a.current, BGM[8])
        self.assertEqual(len(a.ambient), 2)
        self.assertFalse(game.discovered_items or game.story_events)

    def test_layout(self):
        v = self.view
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            screen = pygame.Surface(size)
            seen = set()
            for i, keys in enumerate(v.groups):
                v.action(i)
                for _ in range((len(keys)+6)//7):
                    v.draw(screen, (0, 0))
                    rects = list(v.buttons.values())
                    for j, rect in enumerate(rects):
                        self.assertTrue(screen.get_rect().contains(rect))
                        self.assertEqual(rect.collidelist(rects[j+1:]), -1)
                    seen.update(k for k in v.buttons if k in TRACKS)
                    self.assertTrue(set(MISSING).isdisjoint(v.buttons))
                    v.action("next")
                self.assertEqual(v.page, 0)
            self.assertEqual(seen, set(TRACKS))

    def test_focus_and_volume(self):
        a = self.audio
        self.view.action("SFX_water_ocean")
        a.set_muted(True)
        self.assertEqual(a.channels[1].get_volume(), 0)
        a.set_muted(False)
        a.set_focus(False)
        self.assertFalse(a.play_sfx("SFX_67_go"))
        a.set_focus(True)
        self.assertGreater(a.channels[1].get_volume(), 0)
        self.view.action("back")
        self.assertFalse(pygame.mixer.get_busy())


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.voice = MenuVoice()
        self.audio = Mock(focused=True, previewing=False, muted=False, volume=50)
        self.audio.available.return_value = True

    def tick(self, dt=0, enabled=True, idle=True, received=False):
        return self.voice.update(dt, self.audio, enabled=enabled, idle=idle, received=received)

    def test_once_and_reentry(self):
        self.assertFalse(self.tick(3.599))
        self.assertTrue(self.tick(.001))
        self.tick(received=True)
        self.tick(8, received=True)
        self.audio.play_voice.assert_called_once_with(MENU_VOICE)
        self.tick(enabled=False)
        self.assertTrue(self.tick(3.6))
        self.tick(received=True)
        self.assertEqual(self.audio.play_voice.call_count, 2)

    def test_cancel_and_unavailable(self):
        for name, value in (("muted", True), ("volume", 0), ("previewing", True), ("focused", False)):
            self.tick(enabled=False)
            self.assertTrue(self.tick(3.6))
            prev = getattr(self.audio, name)
            setattr(self.audio, name, value)
            self.tick(received=True)
            setattr(self.audio, name, prev)
            self.tick(4, received=True)
        self.tick(enabled=False)
        self.tick(3.6)
        self.tick(enabled=False, received=True)
        self.audio.available.return_value = False
        self.tick(4)
        self.tick(received=True)
        self.audio.play_voice.assert_not_called()


class PreviewLoopTests(unittest.TestCase):
    def test_entry_points(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        runner.run_loop(lambda d: self.frames(d, runner))

    def frames(self, d, r):
        yield []
        v, g, a = d["preview"], d["game"], d["audio"]
        yield r.click(r.last["menu_buttons"]["gm_skip"])
        yield []
        yield r.click(d["gm_skip_buttons"]["audio_preview"])
        self.assertTrue(v.active)
        yield r.click(v.buttons[BGM[1]])
        self.assertEqual(a.current, BGM[1])
        yield r.click(v.buttons[2])
        yield r.click(v.buttons["next"])
        yield r.click(v.buttons["SFX_basket_achievement"])
        self.assertEqual(a.owners, {4: "SFX_basket_achievement"})
        self.assertFalse(g.discovered_items or g.story_events)
        yield r.click(v.buttons["stop"])
        self.assertFalse(a.owners)
        yield r.click(v.buttons["back"])
        self.assertFalse(v.active)
        self.assertEqual(a.target, BGM[1])
        d["apply_developer_preset"]("chapter1_space_a")
        yield []
        yield r.key(pygame.K_F8)
        yield r.click(d["developer_buttons"]["audio_preview"])
        self.assertTrue(v.active)
        before = (g.chapter, g.current_scene, g.current_space, list(g.story_events), list(g.inventory))
        yield r.click(v.buttons["next"])
        yield r.click(v.buttons[BGM[8]])
        yield []
        self.assertEqual(a.current, BGM[8])
        yield r.key(pygame.K_ESCAPE)
        self.assertEqual(before, (g.chapter, g.current_scene, g.current_space, g.story_events, g.inventory))
        self.assertEqual(a.target, BGM[2])
        self.assertIn("SFX_ch1_room_tone", a.ambient.values())
        yield r.key(pygame.K_F8)
        d["apply_developer_preset"]("chapter4_a_run")
        yield []
        yield r.key(pygame.K_F8)
        self.assertNotIn("audio_preview", d["developer_buttons"])
        yield r.key(pygame.K_F8)
        d["start_chapter2_demo"]()
        yield r.key(pygame.K_F8)
        self.assertFalse(d["developer_controller"].is_open)
        self.assertFalse(v.active)
