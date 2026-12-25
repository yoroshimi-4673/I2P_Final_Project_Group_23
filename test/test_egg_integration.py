"""五條支線共用同一輪主線、存檔和正式入口。"""
import json
import os
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4
import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from managers import save_manager
from managers.basketball_manager import BADGE, COURT
from managers.ending_manager import EndingManager
from managers.map_manager import MapManager
from player import Player
from story.water_ending import FILTER, END
from test import test_chapter2_flow as flow, test_full_game_routes as routes
from test.test_basketball import finish, SIZES
from ui.codex_ui import CodexUI

PLUSH = "t0_nailong_plush"
MEDAL = "d67_medal"
REWARDS = (PLUSH, "t0_nailong_badge", "ch2_first_easter_egg", BADGE, MEDAL)
EGGS = [key for key, _ in DEV_PRESETS["彩蛋"]]
ROOT = Path(__file__).resolve().parents[1]


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        # 沿用七條正式路線的隔離存檔及逐頁對話驅動。
        r = self.r = routes.FullGameRoutes()
        self.addCleanup(r.doCleanups)
        r.setUp()
        for slot in (2, 3):
            self.addCleanup(save_manager.get_save_path(slot).unlink, missing_ok=True)
        self.f, self.g, self.story = r.f, r.game, r.story
        self.c = self.f.interaction
        self.b = self.c.basketball
        self.dev = DeveloperController(self.g, self.story, self.c, enabled=True)
        self.save = r.advance.__globals__["save_controller"]
        self.v = self.f.game_ui.get_space_viewport_surface(self.f.screen)
        self.maps = MapManager(self.f.layout, self.f.game_ui, self.g)
        self.p = Player(0, 0, sprite_path="assets/素材庫/角色/main_character.png", visual_scale=1.5)
        self.place = flow.home_function("place_player_on_space_change", {})
        self.open = self.f.open

    def spawn(self):
        self.place(self.g.current_space, None, self.maps, self.p, self.v, self.c, set())

    def near(self, key):
        self.maps.place_player(self.p, self.g.current_space, self.v, entry_object_id=key)
        self.assertTrue(self.c.open_object(key, self.p, self.v))

    def check_rewards(self, expected):
        for key in REWARDS:
            self.assertEqual(self.g.inventory.count(key), int(key in expected), key)
            self.assertEqual(self.g.discovered_items.count(key), int(key in expected), key)
            self.assertFalse(self.g.remove_item(key))
            if key in expected and key != PLUSH:
                self.assertFalse(self.g.grant_achievement(key))

    def wardrobe(self):
        self.open("t0_wardrobe")
        for action in (PLUSH, "ok", "ok", "close"):
            self.f.click(action)
        self.check_rewards(REWARDS[:2])

    def open_corridor_door(self, door):
        if door == "ch2_retro_door":
            self.maps.place_player(self.p, self.g.current_space, self.v, entry_object_id=door)
            self.c.open_object(door, self.p, self.v)
            self.assertTrue(self.f.ui.is_open())
        else:
            self.open(door)

    def retro(self):
        for door in ("ch2_retro_door", "ch2_retro_gate", "ch2_retro_credits_exit", "ch2_retro_exit"):
            self.open_corridor_door(door)
            self.f.click("enter")
            self.spawn()
            if door == "ch2_retro_door":
                self.p.rect.center = self.f.game_ui.base_to_viewport((231, 113), self.v)
                self.assertTrue(self.c.open_object("ch2_retro_pixel", self.p, self.v))
            elif door == "ch2_retro_gate":
                self.f.click("ok")
        self.assertEqual(self.g.current_space, "CH2_CORRIDOR")

    def basketball(self):
        self.near(COURT)
        m = self.b.match
        for _ in range(3):
            self.assertTrue(self.g.egg_save_locked)
            self.f.click("skip")
            finish(m)
            self.b.update(0)
        self.assertTrue(m.champion)
        self.f.click("skip")
        self.f.click("ok")
        self.assertTrue(m.records)
        self.f.click("leave")
        self.assertFalse(self.g.egg_save_locked)

    def race(self, stop=None):
        self.maps.place_player(self.p, "D3", self.v, entry_object_id="d67_corner")
        tick = 0
        self.assertTrue(self.c._open_race(self.p, self.v, lambda: tick))
        tick += 400
        self.c.update_race()
        self.f.click("start")
        if stop != "countdown":
            tick += 3000
            self.c.update_race()
        if stop:
            self.assertEqual(self.c.race.phase, stop)
            self.assertTrue(self.g.egg_save_locked)
        else:
            for round_number in (1, 2, 3):
                if round_number > 1:
                    self.f.click("start")
                    tick += 3000
                    self.c.update_race()
                self.assertEqual(self.c.race.round_number, round_number)
                for i in range(67):
                    tick += 80
                    self.f.click(str(6 + i % 2))
                self.assertEqual(self.g.has_item(MEDAL), round_number == 3)
            self.f.click("ok")
            self.assertEqual(self.c.race.result, "player")
        self.f.click("leave")
        self.assertIsNone(self.c.race)
        self.assertFalse(self.g.egg_save_locked)

    def explore(self, key):
        # 在主線本來經過的房間插入支線，保留原謎題及劇情斷言。
        if key == "t0_height_marks" and not self.g.has_item(PLUSH):
            self.wardrobe()
        if key == "door_t7" and self.g.has_event("t0_completed") and not self.g.has_item(BADGE):
            self.retro()
            self.basketball()
        if key == "d_valve" and not self.g.has_item(MEDAL):
            self.race()
        self.open(key)

    def chapter3(self):
        self.f.open = self.explore
        self.r.drain_dialogues()
        self.r.choose("scene_04_choice", "A")
        for key in ("wardrobe_rift", "ceiling_rift"):
            self.r.interact(key, "enter")
        self.f.enter_chapter2_from_chapter1_exit()
        self.f.play_chapter2_to_anchor()
        self.r.interact("door_d", "enter")
        self.r.drain_dialogues()
        self.assertTrue(self.g.has_event("chapter_2_completed"))
        self.r.drain_dialogues()
        self.assertEqual(self.g.current_space, "D1")
        self.check_rewards(REWARDS[:4])

    def test_e02_three_eggs(self):
        self.chapter3()

    def test_e04_terminal_route(self):
        self.chapter3()
        self.r.interact("d1_bed", "enter")
        self.r.interact("d_valve", "operate")
        self.r.interact("d3_valve_rift", "enter")
        self.check_rewards(REWARDS)
        save_manager.save_game(self.g, 3)
        before_water = (self.g.current_scene, self.g.game_state, self.g.current_space)
        self.assertEqual(self.g.current_space, "D2")
        self.near(FILTER)
        self.f.click("activate")
        water = self.story.water
        tick = water.start
        water.clock = lambda: tick
        for i in range(15):
            self.assertEqual(self.f.dialogue.current_index, i)
            self.assertTrue(self.g.egg_save_locked)
            tick += 1000
            self.f.dialogue.complete_current_line()
            self.story.advance_water()
        self.assertEqual(self.story.finish_dialogue_action(), "water_world")
        with patch.object(self.save, "autosave_active_slot") as auto:
            self.story.register_water_ending(self.r.archive, self.save, (800, 600), trial=False)
            auto.assert_not_called()
        self.save.execute_action(("save", 1), screen_size=(800, 600))
        self.save.execute_action(("save", 2), screen_size=(800, 600))
        for slot in (1, 2):
            self.assertTrue(save_manager.load_game(self.g, slot))
            self.assertEqual((self.g.current_scene, self.g.game_state, self.g.current_space), before_water)
            self.assertFalse(self.g.has_event("ending_water_world"))
            self.assertIsNone(self.g.chapter4_route)
            self.assertFalse(self.g.has_event("chapter_4_completed"))
            self.assertFalse(self.story.chapter3.continue_to_chapter4())
            self.check_rewards(REWARDS)
            save_manager.delete_save(slot)
            self.assertEqual(EndingManager(self.r.archive.path).unlocked(), {"water_world"})

        self.assertTrue(save_manager.load_game(self.g, 3))
        self.assertEqual(self.g.current_space, "D2")
        self.assertEqual(self.r.archive.unlocked(), {"water_world"})
        self.check_rewards(REWARDS)

    def test_e05_retry_and_transfer(self):
        self.dev._chapter2_t0()
        self.open("t0_wardrobe")
        self.f.click(PLUSH)
        self.assertEqual(self.f.ui.mode, "item_notification")
        self.f.ui.close()
        self.check_rewards(REWARDS[:2])
        self.open("t0_wardrobe")
        self.assertFalse(self.f.ui.result["contents"])
        self.f.ui.close()
        self.dev._chapter2_corridor()
        self.story.dismiss_chapter2_entry()
        save_manager.save_game(self.g, 2)
        self.dev._chapter3_d3_initial()
        for phase in ("countdown", "race"):
            self.race(phase)
        self.assertFalse(self.g.has_item(MEDAL))
        self.assertTrue(save_manager.load_game(self.g, 2))
        for between in (False, True):
            self.near(COURT)
            self.f.click("skip")
            if between:
                finish(self.b.match)
                self.assertEqual(self.b.match.phase, "between")
            self.f.click("leave")
            self.assertFalse(self.b.match or self.g.egg_save_locked or self.g.has_item(BADGE))
        for door in ("ch2_retro_door", "ch2_retro_exit"):
            self.open_corridor_door(door)
            self.f.click("enter")
            self.spawn()
        self.assertFalse(self.g.has_event("retro_pixel_found"))
        self.retro()

    def test_e06_slot_isolation(self):
        self.dev._chapter2_t0()
        self.wardrobe()
        save_manager.save_game(self.g, 1)
        self.story.start_new_game()
        self.dev._chapter2_corridor()
        self.story.dismiss_chapter2_entry()
        self.basketball()
        save_manager.save_game(self.g, 2)
        self.assertTrue(self.dev.apply_preset("egg_water_ending", gm=True))
        self.spawn()
        self.story.register_water_ending(self.r.archive, self.save, (800,600), trial=True)
        self.assertFalse(self.r.archive.unlocked())
        self.story.start_chapter2_demo()
        self.assertFalse(self.save.autosave_active_slot((800, 600)))
        self.story.start_new_game()
        for slot in (1, 2, 1):
            self.assertTrue(save_manager.load_game(self.g, slot))
            self.check_rewards(REWARDS[:2] if slot == 1 else (BADGE,))

    def test_demo_blocks_every_preset(self):
        for key in EGGS:
            for gm in (False, True):
                with self.subTest(key=key, gm=gm):
                    self.story.start_chapter2_demo()
                    self.assertFalse(self.dev.apply_preset(key, gm=gm))
                    self.assertTrue(self.g.demo_mode)
                    self.check_rewards(())

    def test_data_and_assets(self):
        def unique(pairs):
            self.assertEqual(len(pairs), len(dict(pairs)))
            return dict(pairs)

        objects = json.loads((ROOT / "data/objects.json").read_text(encoding="utf8"), object_pairs_hook=unique)
        chapters = flow.load_data("codex")["chapters"]
        self.assertEqual([len(c["items"]) for c in chapters], [3, 15, 2, 7])
        self.assertEqual(chapters[2]["items"], ["d_handle", "d67_medal"])
        self.assertNotIn("d_palm", objects)
        items = [key for c in chapters for key in c["items"]]
        self.assertTrue(set(items) <= objects.keys())
        self.assertNotIn("water_world", items)
        for key in REWARDS:
            obj = objects[key]
            self.assertEqual(items.count(key), 1)
            self.assertFalse(obj["consumable"])
            self.assertTrue(obj["description"].strip())
            self.assertEqual(bool(obj.get("achievement")), key != PLUSH)
        for key in ("ch2_retro_pixel", FILTER, COURT):
            self.assertFalse(self.g.add_item(key))
        for obj in objects.values():
            if obj.get("ui_asset"):
                self.assertTrue((ROOT / obj["ui_asset"]).is_file())
        folders = sorted((ROOT / "assets/素材庫/彩蛋素材庫").glob("0*"))
        self.assertEqual([len(list(p.rglob("*.png"))) for p in folders], [26, 4, 9, 30, 60])
        for folder in folders:
            for path in folder.rglob("*.png"):
                self.assertIsNotNone(pygame.image.load(path))

    def test_archive_union(self):
        ids = set(flow.load_data("endings"))
        self.assertEqual(ids, {"tomorrow", "first_day", "one_hundred_one", "world_zero", "water_world", "bad_end_01"})
        archive = self.r.archive
        seen = set()
        for key in sorted(ids):
            for size in SIZES:
                self.g.unlocked_endings = EndingManager(archive.path).unlocked()
                buttons = self.f.game_ui.draw_ending_codex_screen(pygame.Surface(size), self.g, (-1, -1))
                self.assertEqual(set(buttons), seen | {"back"})
            self.assertTrue(archive.unlock(key))
            seen.add(key)
        self.assertEqual(EndingManager(archive.path).unlocked(), ids)

    def test_demo_hidden_items_and_interactions(self):
        self.story.start_chapter2_demo()
        codex = CodexUI(self.f.game_ui, flow.load_data("codex"), self.f.objects)
        for chapter in codex.get_chapters():
            self.assertFalse(set(REWARDS).intersection(codex._visible_items(self.g, chapter)))
        for key in REWARDS[1:]:
            self.assertFalse(self.g.grant_achievement(key))
        for size in SIZES:
            v = self.f.game_ui.get_space_viewport_surface(pygame.Surface(size))
            rects = self.maps.get_object_rects("CH2_CORRIDOR", v)
            for key in (COURT, "ch2_retro_door", FILTER, "d67_corner"):
                self.assertNotIn(key, rects)
                self.assertFalse(self.c.open_object(key, self.p, v))
        self.assertFalse(self.g.egg_save_locked or self.c.race or self.story.water or self.b.match)

    def test_demo_gm_dispatch(self):
        self.story.start_chapter2_demo()
        with patch.object(self.story, "start_new_game") as start:
            jump = flow.home_function("jump_to_gm_stage", dict(game=self.g, start_new_game=start,
                                                             developer_controller=self.dev,
                                                             interaction_controller=self.c))
            jump("chapter2_nailong_owned")
            start.assert_not_called()
        self.assertTrue(self.g.demo_mode)

    def test_trial_exit_clears_locks(self):
        self.assertTrue(self.dev.apply_preset("egg_basketball_intro", gm=True))
        self.spawn()
        env = dict(game=self.g, save_controller=self.save, screen=self.f.screen,
                   last_player_space=None, restore_loaded_session=None, start_new_game=None,
                   reset_gameplay_ui=self.b.close, UI_MENU="menu", gm_trial_mode=True,
                   effects=Mock(pending=[]))
        flow.home_function("handle_save_action", env)(("menu", None))
        self.assertEqual(env["ui_screen"], "menu")
        self.assertEqual(env["effects"].pending, ["ui_back"])
        self.assertFalse(self.g.egg_save_locked or self.g.chapter3_trial or env["gm_trial_mode"])


def make_route(method, with_eggs):
    # 每條路線使用獨立存檔。沿用正式路線的所有斷言，再比對背包和圖鑑。
    def verify(self):
        if with_eggs:
            self.f.open = self.explore
        getattr(self.r, method)()
        self.check_rewards(REWARDS if with_eggs else ())
        self.assertFalse(self.g.egg_save_locked)
        self.assertNotIn("water_world", self.r.archive.unlocked())

    return verify


for route in unittest.defaultTestLoader.getTestCaseNames(routes.FullGameRoutes):
    for case, enabled in (("e01", False), ("e03", True)):
        setattr(IntegrationTests, f"test_{case}_{route[5:]}", make_route(route, enabled))


class MainLoopTests(unittest.TestCase):
    def run_loop(self, scenario):
        # 只替換事件來源，正式主迴圈自行繪製、路由輸入、切換房間。
        path = ROOT / "game_home.py"
        d = {"__name__": "__main__", "__file__": str(path)}
        frames = scenario(d)

        class Done(Exception):
            pass

        def poll():
            try:
                return next(frames)
            except StopIteration:
                raise Done

        self.addCleanup(pygame.quit)
        tmp = Path(gettempdir()) / ("eggs-" + uuid4().hex)
        tmp.mkdir()
        self.addCleanup(tmp.rmdir)
        for folder, file in (("slots", "slot_1.json"), ("CountTo100", "endings.json")):
            (tmp / folder).mkdir()
            self.addCleanup((tmp / folder).rmdir)
            self.addCleanup((tmp / folder / file).unlink, missing_ok=True)

        self.last = {}

        def capture():
            # 下一幀開始時主迴圈會重設按鈕，點擊上一幀真正畫出的矩形。
            for key in ("menu_buttons", "interaction_buttons", "ending_buttons", "settings_buttons"):
                self.last[key] = d[key]

        with (
            patch.dict(os.environ, {"LOCALAPPDATA": str(tmp)}),
            patch.object(save_manager, "SAVE_DIR", tmp / "slots"),
            patch.object(pygame.display, "flip", capture),
            patch.object(pygame.event, "get", poll),
            self.assertRaises(Done),
        ):
            exec(compile(path.read_text(encoding="utf8"), str(path), "exec"), d)

    @staticmethod
    def click(rect):
        return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)]

    @staticmethod
    def key(k):
        return [pygame.event.Event(pygame.KEYDOWN, key=k)]

    def test_demo_tutorial(self):
        self.run_loop(self.demo_tutorial)

    def demo_tutorial(self, d):
        yield []
        game, ui = d["game"], d["game_ui"]
        d["show_interaction_markers"] = True
        d["start_chapter2_demo"]()
        self.assertFalse(d["show_interaction_markers"])
        with patch.object(ui, "draw_tutorial_hint", wraps=ui.draw_tutorial_hint) as draw:
            yield []
            self.assertTrue(d["story_manager"].chapter2_entry_playing)
            draw.assert_not_called()
            d["skip_current_dialogue"]()
            yield []
            draw.assert_called()
        for step, (room, event) in enumerate(zip(
                ("CH2_CORRIDOR", "T0", "T7", "T3", "CH2_CORRIDOR"),
                ("move", "marker", "interact", "hotbar", "codex")), 1):
            game.current_space = room
            yield []
            self.assertFalse(game.has_event("tutorial_closed"))
            self.assertIn(f"{step}/5", ui.get_current_tutorial_text(game))
            game.complete_event(f"tutorial_{event}_done")
            if step == 3:
                game.add_item("t3_note")
        self.assertIsNone(ui.get_current_tutorial_text(game))
        d["leave_chapter2_demo"]()
        d["start_chapter2_demo"]()
        d["skip_current_dialogue"]()
        self.assertIn("1/5", ui.get_current_tutorial_text(game))
        game.demo_mode = False
        self.assertIsNone(ui.get_current_tutorial_text(game))

    def test_all_cards(self):
        self.run_loop(self.cards)

    def cards(self, d):
        yield []
        yield [pygame.event.Event(pygame.VIDEORESIZE, w=640, h=480, size=(640, 480))]
        yield []
        self.assertEqual(d["screen"].get_size(), (800, 600))
        g, c, s = d["game"], d["interaction_controller"], d["story_manager"]
        self.assertEqual(len(EGGS), 24)
        expected = []
        for gm in (True, False):
            for i, name in enumerate(EGGS):
                if gm:
                    yield self.click(self.last["menu_buttons"]["gm_skip"])
                    yield []
                    yield self.click(d["gm_skip_buttons"]["chapters"][9])
                    yield []
                    stages = d["gm_skip_buttons"]["stages"]
                    self.assertEqual([key for _, key in stages], EGGS)
                    yield self.click(stages[i][0])
                else:
                    yield self.key(pygame.K_F8)
                    yield self.click(d["developer_buttons"]["彩蛋"])
                    yield self.click(d["developer_buttons"][name])
                yield []
                yield []
                self.assertTrue(g.egg_save_locked and g.chapter3_trial and d["gm_trial_mode"], name)
                self.assertFalse(c.race_preset or c.water_preset or c.basketball.preset, name)
                self.assertFalse(d["ending_manager"].unlocked())
                self.assertFalse(d["save_controller"].autosave_active_slot((640, 480)))
                state = (g.current_space, g.current_scene, d["interaction_ui"].mode,
                         tuple(g.inventory), c.race and c.race.phase, s.water and s.water.shot,
                         c.basketball.match and c.basketball.match.phase)
                if gm:
                    expected.append(state)
                    d["open_game_save"](return_after_save=True)
                    yield []
                    self.assertEqual(d["ui_screen"], d["UI_MENU"])
                    self.assertFalse(g.egg_save_locked or g.chapter3_trial or d["gm_trial_mode"])
                    self.assertFalse(g.inventory or s.water or s.water_pending or c.race or c.basketball.match)
                    self.assertFalse(c.item_notification_queue or d["interaction_ui"].notification)
                else:
                    self.assertEqual(state, expected[i], name)
        yield self.key(pygame.K_F8)
        yield self.click(d["developer_buttons"]["Chapter 1"])
        yield self.click(d["developer_buttons"]["chapter1_space_b"])
        yield []
        self.assertEqual(g.current_space, "B")
        self.assertFalse(c.race or c.basketball.match or s.water or d["interaction_ui"].notification)
        self.assertFalse(list(save_manager.SAVE_DIR.glob("*")))
        d["start_chapter2_demo"]()
        yield self.key(pygame.K_F8)
        self.assertFalse(d["developer_controller"].is_open)
        for name in EGGS:
            d["jump_to_gm_stage"](name)
            d["apply_developer_preset"](name)
            self.assertTrue(g.demo_mode)
        d["leave_chapter2_demo"]()
        yield []
        self.assertEqual(d["ui_screen"], d["UI_MENU"])

    def test_focus_and_transfer(self):
        self.run_loop(self.focus)

    def focus(self, d):
        yield []
        c, s, g = d["interaction_controller"], d["story_manager"], d["game"]
        d["jump_to_gm_stage"]("egg_67_countdown")
        yield []
        race = c.race
        now = race.origin + 3100
        race.clock = lambda: now
        yield self.key(pygame.K_6)
        yield [pygame.event.Event(pygame.WINDOWFOCUSLOST)]
        self.assertFalse(race.held)
        now += 16000
        yield []
        self.assertEqual(race.result, "computer")
        self.assertTrue(g.egg_save_locked)
        yield [pygame.event.Event(pygame.WINDOWFOCUSGAINED)]
        yield self.key(pygame.K_F8)
        d["apply_developer_preset"]("egg_basketball_jordan")
        yield []
        yield []
        b = c.basketball
        yield self.key(pygame.K_d)
        yield self.click(self.last["interaction_buttons"]["up"])
        yield [pygame.event.Event(pygame.WINDOWFOCUSLOST)]
        elapsed = b.match.elapsed
        yield []
        yield []
        self.assertEqual(b.match.elapsed, elapsed)
        self.assertFalse(b.keys or b.mouse or b.held)
        yield [pygame.event.Event(pygame.WINDOWFOCUSGAINED)]
        yield self.key(pygame.K_F8)
        d["apply_developer_preset"]("egg_water_surge")
        yield []
        self.assertTrue(s.water and g.egg_save_locked)
        self.assertFalse(b.match or c.race)
        yield self.key(pygame.K_F8)
        d["apply_developer_preset"]("chapter1_space_b")
        yield []
        self.assertFalse(s.water or s.water_pending or b.match or c.race)
        self.assertEqual(g.current_space, "B")
        self.assertFalse(d["ending_manager"].unlocked())

    def test_water_exit_load_and_archive(self):
        self.run_loop(self.water)

    def water(self, d):
        yield []
        d["start_new_game"]()
        d["developer_controller"]._chapter3_d2_initial()
        yield []
        yield []
        g, s, p = d["game"], d["story_manager"], d["player"]
        d["save_controller"].active_save_slot = 1
        save_manager.save_game(g, 1)
        d["settings_controller"].autosave_enabled = True
        for abort in (True, False):
            d["map_manager"].place_player(p, "D2", d["vp_surface"], entry_object_id=FILTER)
            yield []
            yield self.key(pygame.K_e)
            yield []
            yield self.click(self.last["interaction_buttons"]["activate"])
            yield []
            self.assertTrue(s.water and g.egg_save_locked)
            original = save_manager.get_save_path(1).read_bytes()
            self.assertEqual(json.loads(original)["session"]["checkpoint_id"], "AS-W01")
            self.assertEqual(json.loads(original)["current_space"], "D2")
            if abort:
                d["open_game_save"](return_after_save=True)
                yield []
                self.assertEqual(d["ui_screen"], d["UI_MENU"])
                self.assertFalse(s.water or s.water_pending or g.egg_save_locked or d["ending_manager"].unlocked())
                d["handle_save_action"](("load", 1))
                yield []
                yield []
                self.assertEqual(g.current_space, "D2")
        tick = s.water.start
        s.water.clock = lambda: tick
        for i in range(15):
            self.assertEqual(d["dialogue_controller"].current_index, i)
            d["dialogue_controller"].complete_current_line()
            tick += 1100
            yield self.key(pygame.K_RETURN)
            yield []
        yield []
        self.assertEqual(g.current_scene, END)
        self.assertEqual(d["ending_manager"].unlocked(), {"water_world"})
        self.assertEqual(save_manager.get_save_path(1).read_bytes(), original)
        self.assertEqual(set(self.last["ending_buttons"]), {"menu"})
        yield self.click(self.last["ending_buttons"]["menu"])
        yield []
        yield self.click(d["save_buttons"]["discard"])
        yield []
        self.assertEqual(d["ui_screen"], d["UI_MENU"])
        self.assertEqual(save_manager.get_save_path(1).read_bytes(), original)
        yield self.click(self.last["menu_buttons"]["codex"])
        yield []
        yield self.click(d["ending_codex_buttons"]["water_world"])
        yield []
        self.assertEqual(d["ending_codex_selection"], "water_world")
        for _ in range(2):
            yield self.click(d["ending_codex_buttons"]["back"])
            yield []
        self.assertEqual(d["ui_screen"], d["UI_MENU"])
        d["handle_save_action"](("load", 1))
        yield []
        self.assertEqual((g.current_space, g.egg_save_locked), ("D2", False))
        self.assertFalse(g.has_event("ending_water_world"))
        yield self.key(pygame.K_e)
        yield []
        yield self.click(self.last["interaction_buttons"]["activate"])
        self.assertTrue(s.water and g.egg_save_locked)
        d["start_new_game"]()
        yield []
        self.assertFalse(g.inventory or g.egg_save_locked or s.water or s.water_pending)
        self.assertEqual(g.unlocked_endings, {"water_world"})
        self.assertNotIn("world_zero", g.unlocked_endings)
