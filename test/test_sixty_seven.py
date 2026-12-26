"""D3 牆角揭露、競賽時間邊界、正式介面與隔離。"""
from dataclasses import asdict
import os
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4
import unittest
from unittest.mock import patch

import pygame
from controllers.developer_controller import DeveloperController
from controllers.hotbar_controller import HotbarController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from managers import save_manager
from managers.interaction_target_manager import InteractionTargetManager, corner_revealed
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from managers.sixty_seven_manager import Race
from player import Player
from test import test_chapter2_flow as flow
from ui.codex_ui import CodexUI

CORNER = "d67_corner"
MEDAL = "d67_medal"
SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))


class RaceTests(unittest.TestCase):
    def setUp(self):
        self.time = 0
        self.r = Race(lambda: self.time)

    def start(self):
        self.time = 390
        self.r.update()
        self.r.start()
        self.time += 3000

    def test_countdown_keys_progress_timeout(self):
        r = self.r
        self.start()
        self.time -= 1
        r.press(9)
        self.assertEqual((r.phase, r.correct_count, r.mistakes), ("countdown", 0, 0))
        self.time += 1
        r.press(6)
        self.assertEqual((r.phase, r.correct_count, r.next_digit), ("race", 1, 7))
        r.press(6)
        self.assertEqual((r.mistakes, r.total_ms, r.correct_count), (1, 670, 1))
        self.assertTrue(r.error)
        r.press(7)
        self.assertFalse(r.error)
        self.time += 5000
        r.update()
        self.assertEqual(r.computer_count, 33)
        self.time += 4999
        r.press(6)
        self.assertEqual((r.phase, r.correct_count, r.computer_count), ("race", 3, 66))
        self.time += 1
        r.press(7)
        self.assertEqual((r.result, r.computer_count, r.correct_count), ("computer", 67, 3))
        self.assertEqual(r.events.count("67_go"), 1)
        self.assertEqual(r.events.count("67_countdown"), 1)
        self.assertEqual(r.events.count("67_penalty"), 1)
        self.assertEqual(r.events.count("67_result_retry"), 1)

    def test_rounding_and_restart(self):
        for total, result in ((9994, "player"), (9995, "tie"), (10004, "tie"), (10005, "computer")):
            with self.subTest(total=total):
                self.time = 0
                self.r = Race(lambda: self.time)
                r = self.r
                self.start()
                r.press(0)
                self.time += total - 670
                for i in range(67):
                    self.assertEqual(r.next_digit, 6 + i % 2)
                    r.press(6 + i % 2)
                self.assertEqual((r.total_ms, r.correct_count, r.result), (total, 67, result))
                self.time += 20000
                r.press(7)
                self.assertEqual((r.total_ms, r.result), (total, result))
                r.start()
                self.assertEqual((r.correct_count, r.mistakes, r.total_ms, r.result), (0, 0, 0, None))


class CornerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = f = flow.Chapter2FlowTests()
        f.screen = pygame.Surface((800, 600))
        f.setUp()
        self.g, self.ui, self.c = f.game, f.game_ui, f.interaction
        self.maps = MapManager(f.layout, self.ui, self.g)
        self.targets = InteractionTargetManager(f.layout, self.ui, self.g)
        self.p = Player(0, 0, sprite_path="assets/素材庫/角色/main_character.png", visual_scale=1.5)
        self.nav = NavigationController(PathfindingManager(self.ui), self.p, self.g, self.targets, self.c)
        self.dev = DeveloperController(self.g, f.story, self.c, enabled=True)
        self.dev._chapter3_d3_initial()
        self.time = 0
        self.resize((800, 600))
        self.codex = CodexUI(self.ui, flow.load_data("codex"), f.objects)
        self.codex.select_chapter("chapter_3")

    def resize(self, size):
        self.f.screen = pygame.Surface(size)
        self.v = self.ui.get_space_viewport_surface(self.f.screen)
        self.maps.place_player(self.p, "D3", self.v)
        data = self.maps.build_space_runtime_data("D3", self.v)
        self.objects, self.areas = data["object_rects"], data["interaction_rects"]
        self.poly = data["walkable_polygon"]

    def near(self):
        self.maps.place_player(self.p, "D3", self.v, entry_object_id=CORNER)
        self.assertTrue(self.p.is_footprint_walkable(self.p.rect.center, [], self.poly))

    def mouse(self):
        pos = self.ui.viewport_to_screen(self.objects[CORNER].center, self.f.screen)
        self.nav.navigate_to_click(self.ui.screen_to_viewport(pos, self.f.screen), self.v, [], self.poly,
                                   self.objects, self.areas)

    def target(self):
        return self.targets.get_interaction_target(self.p, "D3", self.objects, self.areas, self.v)

    def key(self, key, kind=pygame.KEYDOWN, repeat=False):
        self.c.handle_key(pygame.event.Event(kind, key=key, repeat=repeat))

    def shot(self, name, codex=False):
        s = self.f.screen
        s.fill((14, 22, 24))
        self.ui.draw_space(self.v, self.g, (-1, -1))
        self.ui.draw_interaction_markers(self.v, self.g, self.objects, self.p, self.areas)
        self.p.draw(self.v)
        self.ui.draw_space_hud(s, self.g)
        if self.f.ui.is_open():
            for rect in self.f.ui.draw(s, (-1, -1)).values():
                self.assertTrue(s.get_rect().contains(rect))
        if codex:
            self.codex.draw(s, self.g, (-1, -1))
        if os.getenv("SHOT67") and s.get_width() == 800:
            pygame.image.save(s, Path(os.environ["SHOT67"]) / (name + ".png"))

    def tick(self, ms):
        self.time += ms
        self.c.update_race()

    def open(self):
        self.near()
        self.assertTrue(self.c._open_race(self.p, self.v, lambda: self.time))
        self.tick(390)
        self.f.click("start")
        self.tick(3000)

    def test_reveal_and_context(self):
        base = pygame.Surface((1600, 1200))
        for x, allowed in ((1446, False), (1447, True), (1448, True)):
            self.p.rect.center = (x, 912)
            self.assertEqual(corner_revealed(self.g, self.p, base, self.f.layout), allowed)
        self.near()
        self.g.enter_space("D1")
        self.assertFalse(self.c.open_object(CORNER, self.p, self.v))
        self.g.enter_space("D3")
        self.g.chapter = 1
        self.assertFalse(self.c.open_object(CORNER, self.p, self.v))
        self.g.chapter = 3
        self.assertFalse(self.c.open_object(CORNER))
        self.g.demo_mode = True
        self.assertNotIn(CORNER, self.maps.get_object_rects("D3", self.v))
        self.assertFalse(self.c.open_object(CORNER, self.p, self.v))
        self.assertFalse(self.g.grant_achievement(MEDAL))
        self.assertFalse(self.dev.apply_preset("egg_67_owned", gm=True))
        self.assertNotIn(MEDAL, self.codex.draw(self.f.screen, self.g, (0, 0))["items"])

    def test_controls_at_four_sizes(self):
        for size in SIZES:
            with self.subTest(size=size):
                self.resize(size)
                self.shot("01-far")
                self.assertIsNone(self.target())
                self.mouse()
                self.assertFalse(self.p.path_points)
                self.assertFalse(self.c.open_object(CORNER, self.p, self.v))
                self.near()
                self.shot("02-near")
                state = self.p.rect.copy(), self.p.direction, asdict(self.g.chapter3_mechanisms)
                self.assertTrue(self.c.open_object(self.target()["id"], self.p, self.v))
                self.key(pygame.K_ESCAPE)
                self.mouse()
                r = self.c.race
                self.time = r.origin
                r.clock = lambda: self.time
                self.assertTrue(self.g.egg_save_locked)
                self.tick(325)
                self.shot("03-intro")
                self.tick(65)
                self.assertEqual(r.phase, "rules")
                self.assertFalse(self.g.egg_save_locked)
                self.shot("04-rules")
                self.f.click("start")
                self.shot("05-countdown")
                self.assertTrue(self.g.egg_save_locked)
                self.key(pygame.K_7)
                self.key(pygame.K_7, pygame.KEYUP)
                self.tick(3000)
                self.key(pygame.K_a)
                self.key(pygame.K_6)
                self.key(pygame.K_6)
                self.key(pygame.K_6, repeat=True)
                self.key(pygame.K_KP7)
                self.f.click("6")
                self.assertEqual((r.correct_count, r.mistakes), (3, 0))
                self.tick(1200)
                self.shot("06-progress")
                self.f.click("6")
                self.shot("07-penalty")
                self.assertEqual(r.mistakes, 1)
                self.f.click("leave")
                self.assertIsNone(self.c.race)
                self.assertFalse(self.g.egg_save_locked or self.g.has_item(MEDAL))
                self.assertEqual((self.p.rect, self.p.direction, asdict(self.g.chapter3_mechanisms)), state)
                self.shot("13-return")

    def test_outcomes_medal_and_slots(self):
        folder = Path(gettempdir()) / ("race-" + uuid4().hex)
        folder.mkdir()
        self.addCleanup(folder.rmdir)
        with patch.object(save_manager, "SAVE_DIR", folder):
            for slot in (1, 2):
                self.addCleanup(save_manager.get_save_path(slot).unlink, missing_ok=True)
            save_manager.save_game(self.g, 2)
            self.open()
            for total, result, name in ((9995, "tie", "09-tie"), (10005, "computer", "10-computer"),
                                        (8500, "player", "08-round1"), (7900, "player", "08-round2"),
                                        (6500, "player", "08-win"), (9000, "player", "08-repeat")):
                r = self.c.race
                self.assertTrue(self.g.egg_save_locked)
                with self.assertRaises(ValueError):
                    save_manager.save_game(self.g, 1)
                self.f.click("7")
                self.tick(total - 670)
                for i in range(67):
                    r.press(6 + i % 2)
                self.c.update_race()
                self.assertEqual(r.result, result)
                self.assertFalse(self.g.egg_save_locked)
                if total == 6500:
                    self.assertEqual(self.f.ui.notification["sound_event"], "achievement_unlocked")
                    self.shot("11-medal")
                    self.f.click("ok")
                self.assertEqual(self.f.ui.mode, "sixty_seven")
                self.assertEqual(self.g.inventory.count(MEDAL), int(total in (6500, 9000)))
                self.shot(name)
                if total != 9000:
                    self.f.click("start")
                    self.tick(3000)
            self.f.click("leave")
            self.assertFalse(self.g.remove_item(MEDAL))
            self.assertTrue(self.codex.is_unlocked(self.g, MEDAL))
            self.codex.select_item(MEDAL)
            self.shot("12-codex", True)
            HotbarController(self.g, self.ui, self.f.ui, self.c).open_item(MEDAL)
            self.f.click("close")
            save_manager.save_game(self.g, 1)
            for slot in (2, 1):
                self.assertTrue(save_manager.load_game(self.g, slot))
                self.assertEqual(self.g.has_item(MEDAL), slot == 1)
                self.assertEqual(self.g.has_discovered_item(MEDAL), slot == 1)

    def test_frames_rules_and_save_guard(self):
        self.near()
        save = SaveController(game=self.g)
        save.active_save_slot = 1
        with patch.object(save_manager, "save_game") as write:
            self.assertTrue(self.c._open_race(self.p, self.v, lambda: self.time))
            self.assertEqual(self.f.ui.result["sound_events"], ("67_rival_arrival",))
            for i in range(6):
                with patch.object(self.ui, "draw_asset", wraps=self.ui.draw_asset) as draw:
                    self.f.ui.draw(self.f.screen, (0, 0))
                    asset = draw.call_args.args[1]
                    self.assertTrue(asset.endswith(f"過場_挑戰者登場/{i + 1:02}.png"))
                    self.assertIsNotNone(self.ui.load_image(asset))
                self.assertTrue(self.g.egg_save_locked)
                save.execute_action(("save", 1))
                self.assertFalse(save.autosave_active_slot((800, 600)))
                self.tick(65)
            self.assertEqual(self.c.race.phase, "rules")
            with patch.object(self.ui, "font_ui", wraps=self.ui.font_ui) as font:
                self.f.ui.draw(self.f.screen, (0, 0))
                texts = [call.args[0] for call in font.render.call_args_list]
                self.assertIn("從 6 開始，交替按 6、7，共按對 67 下。", texts)
                self.assertIn("按錯不計次，每次加罰 0.67 秒。", texts)
                self.assertNotIn("電腦 15 秒完成，按錯不計次，每次加罰 0.67 秒。", texts)
            self.f.click("start")
            for ms in (2999, 1):
                self.tick(ms)
                self.assertTrue(self.g.egg_save_locked)
                save.execute_action(("save", 1))
                self.assertFalse(save.autosave_active_slot((800, 600)))
            write.assert_not_called()
            self.tick(10000)
            self.assertEqual(self.c.race.result, "computer")
            self.assertFalse(self.g.egg_save_locked or self.g.has_item(MEDAL))

    def test_trial_presets(self):
        place = flow.home_function("place_player_on_space_change", {})
        for gm in (True, False):
            for suffix, phase in (("entrance", None), ("intro", "intro"), ("countdown", "countdown"),
                                  ("result", "result"), ("owned", None)):
                self.assertTrue(self.dev.apply_preset("egg_67_" + suffix, gm=gm))
                place("D3", None, self.maps, self.p, self.v, self.c, set())
                self.assertEqual(getattr(self.c.race, "phase", None), phase)
                self.assertEqual(self.g.has_item(MEDAL), suffix in ("owned", "result"))
                self.assertTrue(self.g.egg_save_locked and self.g.chapter3_trial)
                save = SaveController(game=self.g)
                save.active_save_slot = 1
                with patch.object(save_manager, "save_game") as write:
                    save.execute_action(("save", 1))
                    self.assertFalse(save.autosave_active_slot((800, 600)))
                    write.assert_not_called()
