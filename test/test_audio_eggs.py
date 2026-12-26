import unittest
from unittest.mock import Mock

import pygame

from managers.audio_events import AudioEvents
from managers.audio_manager import AudioManager, BGM, TRACKS
from managers.basketball_manager import Actor
from test import test_egg_integration as eggs
from test import test_water_ending as water


class EggAudioTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.case = case = eggs.IntegrationTests()
        self.addCleanup(case.doCleanups)
        case.setUp()
        self.bind(case)

    def bind(self, case):
        self.c, self.g, self.f = case.c, case.g, case.f
        self.events = AudioEvents(self.g, self.f.dialogue, self.f.ui, self.f.puzzle, case.save, self.c)
        self.backend = Mock()
        self.collect()

    def collect(self):
        for _ in range(2):
            self.events.observe("game", None, (None,))
        self.events.flush(self.backend)
        keys = [c.args[0] for c in self.backend.play_sfx.call_args_list]
        self.backend.reset_mock()
        for key in keys:
            self.assertIn(key, TRACKS)
        return keys

    def preset(self, key):
        self.events.reset()
        self.assertTrue(self.case.dev.apply_preset(key))
        self.case.spawn()
        self.assertEqual(self.collect(), [])

    def test_nailong_notifications(self):
        self.preset("chapter2_nailong")
        self.f.open("t0_wardrobe")
        self.collect()
        self.f.click(eggs.PLUSH)
        self.assertNotIn("SFX_nailong_achievement", self.collect())
        self.f.click("ok")
        self.assertEqual(self.collect(), ["SFX_nailong_achievement"])
        self.f.click("ok")
        self.assertNotIn("SFX_nailong_achievement", self.collect())
        self.preset("chapter2_nailong_owned")
        self.events.reset()
        self.assertEqual(self.collect(), [])

    def test_retro(self):
        self.preset("egg_retro_unsolved")
        e = self.case
        e.p.rect.center = (0, 0)
        self.assertFalse(self.c.open_object("ch2_retro_pixel", e.p, e.v))
        self.assertEqual(self.collect(), [])
        e.p.rect.center = self.f.game_ui.base_to_viewport((231, 113), e.v)
        self.assertTrue(self.c.open_object("ch2_retro_pixel", e.p, e.v))
        self.assertEqual(self.collect(), ["SFX_retro_pickup"])
        self.c.open_object("ch2_retro_pixel", e.p, e.v)
        self.assertEqual(self.collect(), [])
        for i in range(2):
            self.f.open("ch2_retro_gate")
            self.assertNotIn("SFX_retro_secret_door", self.collect())
            self.f.click("enter")
            self.assertEqual(self.collect(), ["SFX_retro_secret_door"])
            e.spawn()
            self.assertEqual(self.collect(), [] if i else ["SFX_retro_achievement"])
            if not i:
                self.f.click("ok")
                self.collect()
                self.f.open("ch2_retro_credits_exit")
                self.f.click("enter")
                e.spawn()
                self.collect()

    def start_race(self):
        self.preset("chapter3_d3_initial")
        e = self.case
        e.maps.place_player(e.p, "D3", e.v, entry_object_id="d67_corner")
        self.tick = 0
        self.assertTrue(self.c._open_race(e.p, e.v, lambda: self.tick))
        self.assertEqual(self.collect(), ["SFX_67_rival_arrival"])
        self.tick = 390
        self.c.update_race()
        self.f.click("start")
        self.assertEqual(self.collect(), ["SFX_67_countdown"])

    def test_countdown_and_keys(self):
        self.start_race()
        for ms, cue in ((999, None), (1000, "countdown"), (2000, "countdown"),
                        (2999, None), (3000, "go")):
            self.tick = 390 + ms
            self.c.update_race()
            if ms == 2999:
                self.f.click("6")
            self.assertEqual(self.collect(), ["SFX_67_" + cue] if cue else [])
        for key in (pygame.K_6, pygame.K_6, pygame.K_KP7, pygame.K_a):
            self.c.race_key(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.c.race_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_KP6, repeat=True))
        self.f.click("7")
        self.f.click("6")
        self.assertEqual(self.collect(), ["SFX_67_key_6", "SFX_67_key_7", "SFX_67_penalty", "SFX_67_key_6"])

    def test_race_repeat_result_and_exit(self):
        self.start_race()
        for result in ("player", "player", "tie", "computer", "player"):
            self.tick += 3000
            self.c.update_race()
            self.assertEqual(self.collect(), ["SFX_67_go"])
            self.tick += {"player": 6000, "tie": 6699, "computer": 6700}[result]
            if result == "computer":
                self.c.update_race()
            else:
                for i in range(67):
                    self.c.race.press(6 + i % 2)
                    self.c.update_race()
            self.assertEqual(self.c.race.result, result)
            sounds = self.collect()
            self.assertEqual(sounds[-1], "SFX_67_result_win" if result == "player" else "SFX_67_result_retry")
            self.assertEqual(len(sounds), 1 if result == "computer" else 68)
            if self.f.ui.mode == "item_notification":
                self.f.click("ok")
                self.assertEqual(self.collect(), [])
            self.f.click("start")
            self.assertEqual(self.collect(), ["SFX_67_countdown"])
        self.tick += 3000
        self.c.update_race()
        self.c.close_race()
        self.assertNotIn("SFX_67_go", self.collect())

    def test_race_focus_skip(self):
        self.start_race()
        self.tick += 2100
        self.c.update_race()
        self.assertEqual(self.collect(), ["SFX_67_countdown"])
        self.tick += 1000
        self.c.update_race()
        a = AudioManager()
        self.addCleanup(a.stop_all)
        a.set_focus(False)
        self.events.flush(a)
        a.set_focus(True)
        self.assertEqual(self.collect(), [])
        self.assertFalse(a.cache)

    def test_channel_retrigger(self):
        mixer = Mock()
        mixer.Channel.side_effect = lambda i: Mock(get_busy=Mock(return_value=True))
        a = AudioManager(mixer)
        for key in ("basket_bounce", "basket_squeak", "67_key_6", "67_key_7"):
            self.assertTrue(a.play_sfx("SFX_" + key))
        for i in range(67):
            self.assertTrue(a.play_sfx("SFX_67_key_" + str(6 + i % 2)))
        self.assertTrue(a.play_sfx("SFX_67_result_win"))
        for _ in range(10):
            a.play_sfx("SFX_67_key_6")
        self.assertIn("SFX_67_result_win", a.owners.values())
        self.assertEqual(len(a.channels), 8)
        self.assertEqual(mixer.Sound.call_count, 5)

    def test_water(self):
        w = water.WaterTests()
        self.addCleanup(w.doCleanups)
        w.setUp()
        self.bind(w)
        mixer = Mock()
        mixer.Channel.side_effect = lambda i: Mock()
        a = AudioManager(mixer)
        w.start()
        sounds = []
        for _ in range(15):
            sounds += self.collect()
            a.sync(self.g, water_shot=self.events.shot)
            a.update(.6)
            w.time += 1000
            w.next_line()
        w.story.finish_dialogue_action()
        self.collect()
        a.sync(self.g, water_shot=self.events.shot)
        self.assertEqual(a.current, BGM[21])
        self.assertEqual(sounds, ["SFX_water_filter", "SFX_water_captain_arrival",
                                  "SFX_water_surge", "SFX_water_launch_sting"])
        a.channels[1].play.assert_called_once_with(a.cache["SFX_water_ocean"], loops=-1)
        self.assertEqual(list(a.ambient.values()), ["SFX_water_ocean"])
        a.sync(self.g, menu=True)
        a.update(.61)
        self.assertFalse(a.ambient)
        self.assertEqual(a.current, BGM[1])

    def court(self):
        self.preset("chapter2_corridor")
        self.case.near(eggs.COURT)
        self.collect()
        return self.c.basketball

    def test_court_champion(self):
        b = self.court()
        for attempt in range(2):
            for i, name in enumerate(("jordan", "kobe", "james")):
                b.action("next")
                self.assertEqual(self.collect(), ["SFX_basket_intro_" + name])
                b.action("next")
                self.assertEqual(self.collect(), ["SFX_basket_whistle"])
                eggs.finish(b.match)
                b.update(0)
                sounds = self.collect()
                self.assertIn("SFX_basket_shot", sounds)
                self.assertIn("SFX_basket_score", sounds)
                self.assertIn("SFX_basket_miss", sounds)
                self.assertEqual(sounds.count("SFX_basket_round_win"), 1)
                self.assertEqual(sounds.count("SFX_basket_achievement"), int(not attempt and i == 2))
            b.action("skip")
            self.assertEqual(self.collect(), [])
            if not attempt:
                b.action("ok")
                self.assertEqual(self.collect(), [])
                b.action("retry")
        self.assertEqual(self.g.inventory.count(eggs.BADGE), 1)

    def test_court_loss_skip_and_exit(self):
        b = self.court()
        b.action("skip")
        self.assertEqual(self.collect(), ["SFX_basket_whistle"])
        b.keys.add(pygame.K_d)
        b.update(.05)
        sounds = self.collect()
        self.assertIn("SFX_basket_bounce", sounds)
        self.assertIn("SFX_basket_squeak", sounds)
        eggs.finish(b.match, False)
        b.update(0)
        self.assertEqual(self.collect().count("SFX_basket_round_loss"), 1)
        b.action("skip")
        b.action("retry")
        b.action("next")
        b.close()
        self.assertFalse(any("basket" in k for k in self.collect()))

    def test_defense(self):
        b = self.court()
        b.action("skip")
        self.collect()
        m = b.match
        for gap, windup, expected in ((90, 0, None), (40, 0, "steal"), (40, .1, "block")):
            m.start(1, "")
            m.rival = Actor(m.player.x + gap, m.player.y)
            m.elapsed, m.windup = .3, windup
            b.action("shoot")
            self.assertEqual(self.collect(), [])
            b.action("defend")
            self.assertEqual(self.collect(), ["SFX_basket_" + expected] if expected else [])

