"""籃球天才：時間和亂數可控，不依賴真人操作。"""
import unittest
from math import hypot
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4
from unittest.mock import patch, PropertyMock

import pygame
from test import test_chapter2_flow as flow
from controllers.developer_controller import DeveloperController, DEV_PRESETS
from controllers.navigation_controller import NavigationController
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from managers.interaction_target_manager import InteractionTargetManager, court_revealed
from player import Player
from ui.codex_ui import CodexUI
from controllers.save_controller import SaveController
from managers import save_manager
from managers.basketball_manager import AI, Actor, Match, BADGE, COURT
from ui.basketball_ui import CLIPS, ROOT, frame, scene, sprite


def finish(m, win=True):
    # 全程使用正式投籃及對手起手流程，失敗時保留超時保護。
    m.rng = lambda: .999 if win else 0
    for _ in range(500):
        if m.phase not in ("play", "flight"):
            return
        if m.phase == "play" and not m.owner:
            m.advance(.49 if win else .01)
            m.shoot()
        m.advance(.04)
    raise AssertionError("比賽未結束")


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.m = Match()
        self.m.proceed(True)

    def defense(self, gap=47, windup=0):
        m = self.m
        m.start(1, "")
        m.rival = Actor(m.player.x + gap, m.player.y)
        m.elapsed, m.windup = .3, windup
        return m

    def test_b08_frames(self):
        self.assertEqual(list(CLIPS.values()), [(8, 1.5), (6, .8), (6, .8), (6, 1.), (7, 1.)])
        for clip, (n, seconds) in CLIPS.items():
            for i in range(n):
                self.assertTrue(frame(clip, (i+.1)*seconds/n).endswith(f"{i+1:02}.png"))
            self.assertEqual(frame(clip, 20), frame(clip, seconds-.001))

    def test_b09_story(self):
        m = Match()
        speakers = []
        for _ in range(4):
            for _ in range(2):
                speaker, line, clip = scene(m)
                speakers.append(speaker)
                self.assertTrue(line.endswith(("。", "？")))
                m.proceed()
            if not m.records:
                finish(m)
        self.assertEqual(speakers, ["黎琛", "喬丹", "喬丹", "科比", "科比", "詹姆斯", "詹姆斯", "黎琛"])

    def test_b10_skip(self):
        self.m.proceed(True)
        self.assertEqual((self.m.phase, self.m.index, self.m.results), ("play", 0, []))

    def test_b13_speed(self):
        a = Actor(200, 200)
        a.move(1, 1, 194, .1)
        self.assertAlmostEqual(hypot(a.x-200, a.y-200), 19.4)

    def test_b14_bounds(self):
        a = Actor(200, 200)
        for sign, end in ((1, (585, 318)), (-1, (55, 101))):
            a.move(sign, sign, 194, 10)
            self.assertEqual((a.x, a.y), end)

    def test_b15_separation(self):
        self.defense(0).separate(.04)
        self.assertAlmostEqual(self.m.gap, 9)

    def test_b16_running(self):
        a = self.m.player
        self.assertIn("站立", sprite("黎琛", a))
        frames = set()
        for _ in range(4):
            a.move(1, 0, 194, .101)
            frames.add(sprite("黎琛", a))
        self.assertEqual(len(frames), 4)
        a.move(0, 0, 194, .04)
        self.assertIn("站立", sprite("黎琛", a))

    def test_b19_start(self):
        m = self.m
        self.assertEqual((m.owner, m.possession, m.player.x, m.rival.x, m.score), (0, 1, 235, 355, [0, 0]))

    def test_b20_change(self):
        m = self.m
        m.shoot()
        m.advance(.66)
        self.assertEqual((m.owner, m.possession, m.player.x, m.rival.y), (1, 2, 346, 246))

    def test_b21_cycle(self):
        self.m.advance(1.65)
        self.assertAlmostEqual(self.m.aim[1], 0)

    def test_b22_distance(self):
        low = self.m.aim[0]
        self.m.player = Actor(320, 110)
        self.m.rival = Actor(500, 200)
        self.assertLess(self.m.aim[0], low)

    def test_b23_guard(self):
        m = self.defense(54)
        low = m.aim[0]
        m.rival.x -= .01
        self.assertAlmostEqual(m.aim[0] - low, .065)

    def test_b24_range(self):
        m = self.m
        # 105,252 為 5:12:13，改用橫向較長的一邊。
        m.player = Actor(572.01, 189)
        m.shoot()
        self.assertEqual((m.phase, m.owner, m.message), ("play", 0, "離籃框太遠，再往內一步。"))
        m.player.x = 572
        m.shoot()
        self.assertEqual(m.phase, "flight")

    def test_b25_inclusive(self):
        for value in (.5, .78):
            self.setUp()
            with patch.object(Match, "aim", new_callable=PropertyMock, return_value=(.5, value, .78)):
                self.m.shoot()
            self.assertTrue(self.m.flight.made)

    def test_b26_early(self):
        self.m.shoot()
        self.assertFalse(self.m.flight.made)
        self.assertEqual(self.m.message, "出手太早。")

    def test_b27_late(self):
        self.m.advance(.825)
        self.m.shoot()
        self.assertEqual(self.m.message, "力道太大。")

    def test_b28_clock(self):
        m = self.m
        m.advance(12)
        self.assertEqual((m.owner, m.elapsed), (1, 0))
        m.elapsed = 11.99
        m.advance(.01)
        self.assertEqual((m.owner, m.elapsed), (0, 0))

    def test_b29_arc(self):
        m = self.m
        m.advance(.49)
        m.shoot()
        m.advance(.33)
        self.assertAlmostEqual(m.flight.position[1], (225+84)/2-66)
        self.assertEqual(m.score, [0, 0])
        m.advance(.33)
        self.assertEqual(m.score, [1, 0])

    def test_b30_input(self):
        m = self.m
        m.shoot()
        f = m.flight
        m.advance(.3, 1, 1)
        m.shoot()
        m.defend()
        self.assertIs(f, m.flight)
        self.assertEqual((m.elapsed, m.player.x), (0, 235))

    def test_b31_buzzer(self):
        m = self.m
        m.advance(11.99)
        m.shoot()
        m.advance(.66)
        self.assertEqual(m.score, [1, 0])

    def test_b32_once(self):
        m = self.m
        m.advance(.49)
        m.shoot()
        m.advance(1)
        self.assertEqual((m.score, m.events.count("basket_score"), m.events.count("basket_shot")), ([1, 0], 1, 1))

    def test_b33_ai(self):
        self.assertEqual([a[1:-1] for a in AI], [(23,126,66,71,.86,.73),
                         (24,139,113,102,.67,.78), (6,153,32,50,.64,.87)])

    def test_b34_chase(self):
        before = self.m.gap
        self.m.advance(.25)
        self.assertLess(self.m.gap, before)

    def test_b35_lane(self):
        m = self.m
        m.start(1, "")
        m.advance(.7)
        self.assertLess(m.rival.y, 180)
        self.assertEqual(m.windup, 0)
        m.advance(.3)
        self.assertGreater(m.windup, 0)

    def test_b36_release(self):
        for i, ai in enumerate(AI):
            m = self.m
            m.index = i
            m.start(1, "")
            for _ in range(230):
                m.advance(.01)
                if m.windup:
                    break
            self.assertEqual(m.windup, ai.release)
            m.advance(ai.release)
            self.assertEqual(m.phase, "flight")

    def test_b37_pressure(self):
        for gap, roll, made in [(42.99,.4,False),(43,.4,True),(78.99,.6,False),(79,.6,True)]:
            m = self.defense(gap, .01)
            m.rng = lambda: roll
            m.advance(.01)
            self.assertEqual(m.flight.made, made)

    def test_b38_rng(self):
        for roll in (0, .99):
            m = self.defense(80, .01)
            m.rng = lambda: roll
            m.advance(.01)
            self.assertEqual(m.flight.made, roll == 0)

    def test_b39_rhythm(self):
        for t, expected in ((.18,None),(.56,None),(1.42,"steal")):
            self.m.elapsed = t
            self.assertEqual(self.m.window, expected)

    def test_b40_james(self):
        self.m.elapsed = .46
        self.assertEqual(self.m.window, "steal")
        self.m.index = 2
        self.assertIsNone(self.m.window)

    def test_b41_steal(self):
        for gap in (47, 47.01):
            m = self.defense(gap)
            m.defend()
            self.assertEqual(m.owner, int(gap > 47))

    def test_b42_block(self):
        for gap in (67, 67.01):
            m = self.defense(gap, .5)
            m.defend()
            self.assertEqual(m.owner, int(gap > 67))

    def test_b43_priority(self):
        m = self.defense(40, .5)
        m.defend()
        self.assertEqual(m.events[-1], "basket_block")

    def test_b44_cooldown(self):
        m = self.defense(68)
        m.defend()
        self.assertEqual((m.cooldown, m.effect), (.64, .32))
        m.advance(.63)
        m.defend()
        m.advance(.01)
        self.assertEqual(m.cooldown, 0)

    def test_b46_target(self):
        finish(self.m)
        self.assertEqual((self.m.score, self.m.phase), ([3, 0], "between"))

    def test_b47_order(self):
        for name in ("喬丹", "科比", "詹姆斯"):
            self.assertEqual(self.m.ai.name, name)
            finish(self.m)
            self.m.proceed(True)
        self.assertTrue(self.m.champion)

    def test_b48_history(self):
        finish(self.m)
        self.m.proceed(True)
        self.assertEqual((self.m.results, self.m.score, self.m.possession), ([("喬丹", 3, 0)], [0, 0], 1))


ROOM = "CH2_CORRIDOR"
SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))


class CourtTests(unittest.TestCase):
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
        self.b = self.c.basketball
        self.maps = MapManager(f.layout, self.ui, self.g)
        self.targets = InteractionTargetManager(f.layout, self.ui, self.g)
        self.p = Player(0, 0, sprite_path="assets/素材庫/角色/main_character.png", visual_scale=1.5)
        self.paths = PathfindingManager(self.ui)
        self.nav = NavigationController(self.paths, self.p, self.g, self.targets, self.c)
        self.dev = DeveloperController(self.g, f.story, self.c, enabled=True)
        f.story.start_chapter2()
        self.resize((800, 600))
        self.codex = CodexUI(self.ui, flow.load_data("codex"), f.objects)
        self.codex.select_chapter("chapter_2")

    def resize(self, size):
        self.f.screen = pygame.Surface(size)
        self.v = self.ui.get_space_viewport_surface(self.f.screen)
        self.maps.place_player(self.p, ROOM, self.v, entry_object_id=COURT)
        data = self.maps.build_space_runtime_data(ROOM, self.v)
        self.objects, self.areas = data["object_rects"], data["interaction_rects"]
        self.poly = data["walkable_polygon"]
        self.obs = [*data["collision_rects"].values(), *data["collision_polygons"].values()]

    def reveal(self):
        return court_revealed(self.g, self.p, self.v, self.f.layout)

    def open(self):
        self.assertTrue(self.c.open_object(COURT, self.p, self.v))
        return self.b.match

    def click(self):
        self.nav.navigate_to_click(self.objects[COURT].center, self.v, self.obs, self.poly,
                                   self.objects, self.areas)

    def key(self, k, kind=pygame.KEYDOWN):
        self.b.event(pygame.event.Event(kind, key=k), {})

    def draw(self):
        return self.f.ui.draw(self.f.screen, (-1, -1))

    def win(self):
        m = self.b.match
        for _ in range(3):
            self.b.action("skip")
            finish(m)
            self.b.update(0)
        return m

    def test_b01_entrance(self):
        obj = self.f.layout["spaces"][ROOM]["objects"][COURT]
        self.assertEqual([obj[k] for k in ("x", "y", "width", "height")], [592,462,28,28])
        self.assertFalse(self.g.add_item(COURT))
        self.assertIn(COURT, self.objects)

    def test_b02_boundary(self):
        self.v = pygame.Surface((800, 600))
        for x in (521,522,690,691):
            self.p.rect.center = x, 476
            self.assertEqual(self.reveal(), 522 <= x <= 690)
            with patch.object(self.ui, "draw_shared_ui_asset", return_value=True) as draw:
                self.ui.draw_interaction_markers(self.v, self.g, {COURT: pygame.Rect(592, 462, 28, 28)}, self.p, {}, show_all=False)
                self.assertEqual(draw.called, 522 <= x <= 690)

    def test_b03_far(self):
        self.maps.place_player(self.p, ROOM, self.v)
        self.assertFalse(self.reveal())
        self.click()
        self.assertFalse(self.p.path_points)
        self.assertFalse(self.c.open_object(COURT, self.p, self.v))
        self.assertIsNone(self.b.match)

    def test_b04_near(self):
        for size in SIZES:
            self.resize(size)
            target = self.targets.get_interaction_target(self.p, ROOM, self.objects, self.areas, self.v)
            self.assertEqual(target["id"], COURT)
            self.open()
            self.b.close()
            self.click()
            self.assertEqual(self.b.match.phase, "intro")
            self.b.close()

    def test_b05_paths(self):
        for size in SIZES:
            self.resize(size)
            goal = self.p.rect.center
            self.assertTrue(self.reveal())
            self.assertTrue(self.p.is_footprint_walkable(goal, self.obs, self.poly))
            for door in (None, "door_t0", "door_t3", "door_t7"):
                self.maps.place_player(self.p, ROOM, self.v, entry_object_id=door)
                path = self.paths.find_path(ROOM, self.v, self.p, goal, self.obs, self.poly)
                self.assertEqual(path[-1], goal)

    def test_b06_no_requirements(self):
        self.g.inventory.clear()
        self.g.story_events.clear()
        self.assertEqual(self.open().index, 0)

    def test_b07_assets(self):
        paths = list(Path(ROOT).rglob("*.png"))
        self.assertEqual(len(paths), 60)
        for p in paths:
            self.assertIsNotNone(self.ui.load_image(p.as_posix()))
        for name, size in (("半場籃球場背景", (640,360)), ("比賽用籃球", (24,24))):
            self.assertEqual(self.ui.load_image(ROOT+name+".png").get_size(), size)
        for name in ["黎琛", *(ai.name for ai in AI)]:
            for pose in ["站立", *(f"跑步_{n}" for n in range(1,5))]:
                self.assertEqual(self.ui.load_image(f"{ROOT}球場角色/{name}_{pose}.png").get_size(), (64,78))

    def test_b11_keys(self):
        m = self.open()
        m.proceed(True)
        self.key(pygame.K_d)
        self.key(pygame.K_LEFT)
        self.b.update(.1)
        self.assertEqual(m.player.x, 235)
        self.key(pygame.K_LEFT, pygame.KEYUP)
        self.b.update(.1)
        self.assertAlmostEqual(m.player.x, 254.4)

    def test_b12_mouse(self):
        m = self.open()
        m.proceed(True)
        buttons = self.draw()
        self.b.click(buttons, buttons["up"].center)
        self.b.event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), buttons)
        self.b.update(.2)
        self.assertAlmostEqual(m.player.y, 250-.105*194)
        self.b.click(buttons, buttons["left"].center)
        self.b.update(.2)
        self.assertAlmostEqual(m.player.x, 235-.2*194)

    def test_b17_resize(self):
        m = self.open()
        m.proceed(True)
        m.advance(.49)
        m.shoot()
        m.advance(.2)
        for size in SIZES:
            self.resize(size)
            self.draw()
            self.assertIs(self.b.match, m)
            self.assertAlmostEqual(m.flight.time, .2)
            self.assertEqual((m.score, m.possession, m.player.x), ([0, 0], 1, 235))

    def test_b18_focus(self):
        m = self.open()
        m.proceed(True)
        self.key(pygame.K_s)
        for kind in (pygame.WINDOWFOCUSLOST, pygame.WINDOWFOCUSGAINED):
            self.b.event(pygame.event.Event(kind), {})
            self.b.update(30)
        self.b.update(.1)
        self.assertAlmostEqual(m.elapsed, .1)
        self.assertEqual(m.player.y, 250)

    def test_b45_hold(self):
        m = self.open()
        m.proceed(True)
        m.start(1, "")
        self.key(pygame.K_f)
        m.advance(.7)
        self.key(pygame.K_f)
        self.assertEqual(m.cooldown, 0)
        m.start(0, "")
        self.key(pygame.K_SPACE)
        m.start(0, "")
        self.key(pygame.K_SPACE)
        self.assertIsNone(m.flight)

    def test_b49_retry(self):
        m = self.open()
        m.proceed(True)
        finish(m, False)
        self.assertEqual(m.phase, "lost")
        self.b.action("skip")
        self.b.action("retry")
        self.assertEqual((self.b.match.results, self.b.match.index, self.b.match.phase), ([],0,"intro"))

    def test_b50_award(self):
        m = self.open()
        for i in range(3):
            self.b.action("skip")
            finish(m)
            self.b.update(.1)
            self.assertEqual(self.g.has_item(BADGE), i == 2)

    def test_b51_repeat(self):
        self.open()
        self.win()
        self.b.close()
        self.open()
        self.win()
        self.b.action("skip")
        self.assertEqual(self.f.ui.mode, "basketball")
        self.assertEqual(self.g.inventory.count(BADGE), 1)
        self.assertFalse(self.g.remove_item(BADGE))

    def test_b52_notification(self):
        self.open()
        m = self.win()
        self.b.action("next")
        self.b.update(.2)
        self.assertEqual(scene(m)[2], "徽章揭曉")
        self.assertEqual(self.f.ui.mode, "basketball")
        self.b.action("skip")
        self.assertEqual(self.f.ui.notification["sound_event"], "achievement_unlocked")
        self.assertEqual(self.g.discovered_items.count(BADGE), 1)
        self.b.action("ok")
        self.assertTrue(m.records)
        self.assertEqual(self.f.ui.mode, "basketball")

    def test_b53_slots(self):
        folder = Path(gettempdir()) / ("basket-" + uuid4().hex)
        folder.mkdir()
        self.addCleanup(folder.rmdir)
        with patch.object(save_manager, "SAVE_DIR", folder):
            for slot in (1, 2):
                self.addCleanup(save_manager.get_save_path(slot).unlink, missing_ok=True)
            save_manager.save_game(self.g, 2)
            self.open()
            self.win()
            self.b.close()
            save_manager.save_game(self.g, 1)
            for i in (2,1):
                self.assertTrue(save_manager.load_game(self.g, i))
                self.assertEqual(self.g.has_item(BADGE), i == 1)
                self.assertEqual(self.codex.is_unlocked(self.g, BADGE), i == 1)

    def test_b54_exit(self):
        state = self.p.rect.copy(), self.p.direction
        self.open().proceed(True)
        self.key(pygame.K_a)
        self.key(pygame.K_ESCAPE)
        self.assertFalse(self.b.keys or self.b.match or self.g.egg_save_locked or self.g.has_item(BADGE))
        self.assertEqual((self.p.rect,self.p.direction), state)
        self.assertEqual(self.open().phase, "intro")

    def test_b55_save(self):
        m = self.open()
        save = SaveController(game=self.g)
        save.active_save_slot = 1
        for phase in ("intro","play","flight","between","play","between","play","won"):
            self.assertEqual(m.phase, phase)
            with patch.object(save_manager, "SAVE_DIR", Path(gettempdir()) / uuid4().hex):
                with self.assertRaises(ValueError):
                    save_manager.save_game(self.g, 1)
            with patch.object(save_manager, "save_game") as write:
                self.assertFalse(save.autosave_active_slot((800,600)))
                write.assert_not_called()
            if phase == "play" and not m.index:
                m.shoot()
            elif phase in ("play","flight"):
                finish(m)
            else:
                self.b.action("skip")
            self.b.update(0)
        self.assertFalse(self.g.egg_save_locked)

    def test_b56_presets(self):
        presets = DEV_PRESETS["彩蛋"]
        self.assertEqual(len(presets), 24)
        for gm in (True, False):
            for (key,_), phase, n in zip(presets[-7:], (None,"intro","play","play","play","won","lost"), (0,0,0,1,2,3,1)):
                self.assertTrue(self.dev.apply_preset(key, gm=gm))
                self.resize((800,600))
                self.b.place(self.p, self.v)
                m = self.b.match
                self.assertEqual(m and m.phase, phase)
                if m:
                    self.assertEqual(len(m.results), n)
                self.assertEqual(self.g.has_item(BADGE), phase == "won")
                self.b.close()
                self.assertTrue(self.g.egg_save_locked)

    def test_b57_demo(self):
        self.g.demo_mode = True
        self.assertNotIn(COURT, self.maps.get_object_rects(ROOM, self.v))
        self.assertFalse(self.c.open_object(COURT, self.p, self.v))
        self.assertFalse(self.g.grant_achievement(BADGE))
        self.assertNotIn(BADGE, self.codex._visible_items(self.g,self.codex.get_selected_chapter()))
        for key,_ in DEV_PRESETS["彩蛋"][-7:]:
            for gm in (True,False):
                self.assertFalse(self.dev.apply_preset(key, gm=gm))
        self.g.demo_mode = False
        self.g.current_space = "E2_HALL"
        self.assertFalse(self.c.open_object(COURT, self.p, self.v))

    def test_b58_hitboxes(self):
        for size in SIZES:
            self.resize(size)
            m = self.open()
            for action in ("skip", "shoot", "leave"):
                buttons = self.draw()
                for rect in buttons.values():
                    self.assertTrue(self.f.screen.get_rect().contains(rect))
                    self.assertEqual(len(rect.collidedictall(buttons, True)), 1)
                self.c.handle_click(buttons, buttons[action].center)
            self.assertEqual(m.phase, "flight")
            self.assertIsNone(self.b.match)

    def test_b59_previous_eggs(self):
        for item in ("t0_nailong_badge", "ch2_first_easter_egg", "d67_medal"):
            self.assertTrue(self.g.grant_achievement(item))
        self.g.complete_event("ending_water_world")
        before = list(self.g.inventory)
        self.open()
        self.win()
        self.b.close()
        self.assertEqual(self.g.inventory, before + [BADGE])
        self.assertTrue(self.g.has_event("ending_water_world"))
        self.assertEqual(len(flow.load_data("endings")), 5)

    def test_b60_routes(self):
        # 與完整套件共用正式路線案例，獨立執行本檔時也能檢查七條路線。
        from test.test_full_game_routes import FullGameRoutes
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(FullGameRoutes)
        result = unittest.TestResult()
        suite.run(result)
        self.assertEqual(result.testsRun, 7)
        self.assertEqual(result.errors + result.failures + result.skipped, [])
