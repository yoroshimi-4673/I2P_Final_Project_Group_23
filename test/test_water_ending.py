"""水世界入口、跨鏡頭計時、永久圖鑑及存檔隔離。"""
from dataclasses import asdict
import json
from pathlib import Path
from tempfile import gettempdir
import unittest
from unittest.mock import patch
from uuid import uuid4

import pygame
from controllers.developer_controller import DeveloperController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from game_states import SPACE, SUCCESS
from managers import save_manager
from managers.ending_manager import ENDINGS, EndingManager
from managers.game_manager import GameManager
from managers.interaction_manager import collect_item
from managers.interaction_target_manager import InteractionTargetManager, filter_revealed
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from story.water_ending import END, FILTER, ROOT, SCENE, WaterSequence, water_audio
from test import test_chapter2_flow as flow

SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))


class WaterTests(unittest.TestCase):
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
        self.g, self.ui, self.c, self.story = f.game, f.game_ui, f.interaction, f.story
        self.maps = MapManager(f.layout, self.ui, self.g)
        self.targets = InteractionTargetManager(f.layout, self.ui, self.g)
        self.p = Player(0, 0, speed=200)
        self.nav = NavigationController(PathfindingManager(self.ui), self.p, self.g, self.targets, self.c)
        self.dev = DeveloperController(self.g, self.story, self.c, enabled=True)
        self.dev._chapter3_d2_initial()
        self.resize((800, 600))
        self.time = 0
        self.folder = Path(gettempdir()) / ("egg-water-" + uuid4().hex)
        self.folder.mkdir()
        self.addCleanup(self.folder.rmdir)
        self.enterContext(patch.object(save_manager, "SAVE_DIR", self.folder))
        self.enterContext(patch.object(save_manager, "LEGACY_SAVE_PATH", self.folder / "legacy.json"))
        for slot in (1, 2, 3):
            self.addCleanup(save_manager.delete_save, slot)
        self.archive = EndingManager(self.folder / "archive.json")
        self.addCleanup(self.archive.path.unlink, missing_ok=True)
        self.save = SaveController(game=self.g, player=self.p, story_manager=self.story,
                                   dialogue_controller=f.dialogue)

    def resize(self, size):
        self.f.screen = pygame.Surface(size)
        self.v = self.ui.get_space_viewport_surface(self.f.screen)
        self.maps.place_player(self.p, "D2", self.v)
        data = self.maps.build_space_runtime_data("D2", self.v)
        self.objects, self.areas = data["object_rects"], data["interaction_rects"]
        self.poly = data["walkable_polygon"]
        self.walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]

    def target(self):
        return self.targets.get_interaction_target(self.p, "D2", self.objects, self.areas, self.v)

    def near(self):
        self.maps.place_player(self.p, "D2", self.v, entry_object_id=FILTER)
        self.assertTrue(self.p.is_footprint_walkable(self.p.rect.center, self.walls, self.poly))
        self.assertEqual(self.target()["id"], FILTER)

    def click_map(self, pos):
        self.nav.navigate_to_click(pos, self.v, self.walls, self.poly, self.objects, self.areas)

    def start(self):
        self.near()
        self.assertTrue(self.c.open_object(FILTER, self.p, self.v))
        self.f.click("activate")
        self.assertEqual(self.g.current_scene, SCENE)
        self.story.water.clock = lambda: self.time
        self.story.water.start = self.time

    def next_line(self):
        self.f.dialogue.complete_current_line()
        return self.story.advance_water()

    def finish(self):
        self.start()
        for index in range(15):
            self.assertEqual(self.f.dialogue.current_index, index)
            self.time += 1000
            self.next_line()
        self.assertEqual(self.story.finish_dialogue_action(), "water_world")
        self.assertEqual((self.g.current_scene, self.g.game_state), (END, SUCCESS))

    def register(self, trial=False):
        self.story.register_water_ending(self.archive, self.save, self.f.screen.get_size(), trial=trial)

    def test_boundary_and_main_room_navigation(self):
        base = pygame.Surface((1600, 1200))
        for y, allowed in ((634, False), (633, True), (632, True), (634, False)):
            self.p.rect.center = 108, y
            self.assertEqual(filter_revealed(self.g, self.p, base, self.f.layout), allowed)
        for size in SIZES:
            with self.subTest(size=size):
                self.resize(size)
                self.assertEqual(self.objects[FILTER], self.ui.scale_rect(self.v, dict(x=38, y=277, width=32, height=39)))
                self.assertIsNone(self.target())
                self.click_map(self.objects[FILTER].center)
                self.assertFalse(self.p.path_points or self.nav.pending_interaction or self.f.ui.is_open())
                self.assertFalse(self.c.open_object(FILTER, self.p, self.v))
                for source in ("d1_cabinet", "d3_valve_rift"):
                    self.maps.place_player(self.p, "D2", self.v, entry_object_id=source)
                    self.click_map(self.ui.base_to_viewport((72, 300), self.v))
                    for _ in range(600):
                        self.nav.update_player(1/60, set(), self.walls, self.poly, self.v, self.objects, self.areas)
                        self.assertTrue(self.p.is_footprint_walkable(self.p.rect.center, self.walls, self.poly))
                        if self.target() and self.target()["id"] == FILTER:
                            break
                    else:
                        self.fail(source)
                    before = self.p.rect.copy(), self.p.direction, asdict(self.g.chapter3_mechanisms)
                    self.click_map(self.objects[FILTER].center)
                    self.assertEqual(self.f.ui.mode, "water_filter")
                    self.assertEqual(set(self.f.ui.draw(self.f.screen, (-1, -1))), {"back", "activate"})
                    self.f.click("back")
                    self.assertEqual(before, (self.p.rect, self.p.direction, asdict(self.g.chapter3_mechanisms)))
                    self.assertEqual((self.g.game_state, self.g.current_space), (SPACE, "D2"))

    def test_guards_and_demo(self):
        self.near()
        self.assertFalse(self.story.start_water(self.f.ui))
        self.assertFalse(self.g.add_item(FILTER))
        self.assertFalse(self.g.discover_item(FILTER))
        collect_item(self.g, FILTER, self.f.objects)
        self.assertNotIn(FILTER, self.g.inventory + self.g.discovered_items)
        self.g.enter_space("E3_MACHINE")
        self.assertNotIn(FILTER, self.maps.get_object_rects("E3_MACHINE", self.v))
        self.assertFalse(self.c.open_object(FILTER, self.p, self.v))
        self.g.enter_space("D2")
        self.assertTrue(self.c.open_object(FILTER, self.p, self.v))
        self.g.demo_mode = True
        self.f.click("activate")
        self.assertIsNone(self.story.water)
        self.f.ui.close()
        self.assertNotIn(FILTER, self.maps.get_object_rects("D2", self.v))
        self.assertFalse(self.c.open_object(FILTER, self.p, self.v))
        self.story.start_dialogue(SCENE)
        self.assertNotEqual(self.f.dialogue.dialogue_id, SCENE)
        self.assertFalse(self.dev.apply_preset("egg_water_ending", gm=True))
        self.g.unlocked_endings = {"water_world"}
        self.assertNotIn("water_world", self.ui.draw_ending_codex_screen(self.f.screen, self.g, (0, 0)))
        self.register()
        self.assertFalse(self.archive.path.exists())

    def test_inspection_context_and_portraits(self):
        self.near()
        self.assertTrue(self.c.open_object(FILTER, self.p, self.v))
        self.f.ui.current_object_id = "d_tank"
        self.assertFalse(self.story.start_water(self.f.ui))
        self.f.ui.current_object_id = FILTER
        self.p.rect.center = self.v.get_rect().center
        self.assertFalse(self.story.start_water(self.f.ui))
        for speaker in ("黎琛", "漂流船長"):
            image = self.ui.story_dialogue_box.resolve_portrait(speaker, SCENE)
            self.assertIs(image, self.ui.load_image(ROOT + speaker + "_對話肖像.png"))
        self.assertIsNotNone(self.ui.load_image(self.f.objects[FILTER]["ui_asset"]))

    def test_animation_boundaries_and_loop(self):
        w = WaterSequence(lambda: self.time)
        for shot, duration, count in (("arrival", 850, 9), ("surge", 1000, 7)):
            w.enter(shot)
            start = self.time
            for i in range(count):
                self.time = start + (duration * i + count - 1) // count
                self.assertEqual(w.frame, i + 1)
            self.time = start + duration - 1
            self.assertFalse(w.ready)
            self.time += 1
            self.assertTrue(w.ready)
            self.time += 5000
            self.assertEqual(w.frame, count)
        w.enter("flood")
        for frame in (1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1):
            w.enter("flood")
            self.assertEqual(w.frame, frame)
            self.time += 275
        self.assertEqual(water_audio(END), ("BGM_21_egg_water", "water_ocean"))

    def test_dialogue_shots_and_resize(self):
        old = asdict(self.g.chapter3_mechanisms), self.g.inventory[:]
        self.start()
        dg, w = self.f.dialogue, self.story.water
        self.assertEqual(len(dg.lines), 15)
        self.assertEqual(dg.lines[-1]["text"], "瘋狂水世界 啟動！")
        shots = ["leak"] * 2 + ["arrival"] + ["flood"] * 4 + ["surge"] + ["sea"] * 6 + ["shout"]
        for i, shot in enumerate(shots):
            self.assertEqual((dg.current_index, w.shot), (i, shot))
            self.assertFalse(self.g.has_event("ending_water_world"))
            self.assertIsNone(self.story.finish_dialogue_action())
            self.assertTrue(self.g.egg_save_locked)
            dg.complete_current_line()
            if shot in ("arrival", "surge"):
                for _ in range(5):
                    self.assertIsNone(self.story.advance_water())
                self.assertEqual(dg.current_index, i)
            if i == 3:
                flood_start = w.start
            if shot == "flood":
                self.assertEqual(w.start, flood_start)
            for size in SIZES:
                screen = pygame.Surface(size)
                w.draw(self.ui, screen)
                buttons = self.ui.story_dialogue_box.draw(screen, dg)
                self.assertTrue(screen.get_rect().contains(buttons["continue"]))
                self.assertNotIn("skip", buttons)
            self.time += 1000
            self.next_line()
        self.assertEqual(self.story.finish_dialogue_action(), "water_world")
        self.assertFalse(self.g.has_event("ending_water_world"))
        self.register()
        self.assertEqual(old, (asdict(self.g.chapter3_mechanisms), self.g.inventory))
        self.assertIsNone(self.g.chapter4_route)
        self.assertFalse(self.g.has_event("chapter_4_completed"))
        self.assertFalse(save_manager.get_save_path(1).exists())

    def test_abort_and_save_protection(self):
        self.save.active_save_slot = 1
        self.start()
        with self.assertRaises(ValueError):
            save_manager.save_game(self.g, 1)
        self.save.execute_action(("save", 2))
        self.assertFalse(self.save.autosave_active_slot((800, 600)))
        self.assertEqual(list(self.folder.iterdir()), [])
        self.story.reset_story_state()
        self.assertIsNone(self.story.water)
        self.assertFalse(self.g.egg_save_locked)
        self.register()
        self.assertFalse(self.archive.path.exists())

    def test_archive_slots_reload_and_legacy(self):
        self.archive.path.write_text('{"unlocked":["tomorrow"]}', encoding="utf8")
        save_manager.save_game(self.g, 3)
        self.save.active_save_slot = 1
        save_manager.save_game(self.g, 1)
        original = save_manager.get_save_path(1).read_bytes()
        self.finish()
        self.register()
        self.assertEqual(save_manager.get_save_path(1).read_bytes(), original)
        self.assertFalse(self.g.egg_save_locked)
        self.assertTrue(self.g.has_event("ending_water_world"))
        self.assertEqual(self.archive.unlocked(), {"tomorrow", "water_world"})
        self.assertFalse(self.archive.unlock("water_world"))
        save_manager.save_game(self.g, 3)  # 模擬舊版終止畫面存檔
        before = (self.p.rect.topleft, self.p.direction)
        self.save.selected_slot = 2
        self.save.execute_action(("save", 2), screen_size=(800, 600))
        with patch.object(self.save, "autosave_active_slot") as auto, patch.object(self.archive, "unlock") as unlock:
            for slot in (1, 2, 3):
                self.assertTrue(save_manager.load_game(self.g, slot))
                if slot in (1, 2):
                    if slot == 2:
                        self.assertFalse(self.g.has_event("ending_water_world"))
                        self.assertTrue(save_manager.load_game(self.g, slot, self.p))
                        self.assertEqual((self.p.rect.topleft, self.p.direction), before)
                    self.assertEqual(self.g.current_space, "D2")
                else:
                    self.assertEqual((self.g.game_state, self.g.current_scene, self.g.current_space), (SUCCESS, END, None))
                    self.assertIsNone(self.g.chapter4_route)
                self.register()
            auto.assert_not_called()
            unlock.assert_not_called()
        save_manager.delete_save(1)
        self.assertEqual(EndingManager(self.archive.path).unlocked(), {"tomorrow", "water_world"})
        path = save_manager.get_save_path(3)
        data = json.loads(path.read_text(encoding="utf8"))
        data["game_state"] = SPACE
        path.write_text(json.dumps(data), encoding="utf8")
        self.assertFalse(save_manager.load_game(GameManager(), 3))

    def test_water_unlock_without_any_slot_write(self):
        save_manager.save_game(self.g, 3)
        before = save_manager.get_save_path(3).read_bytes()
        self.finish()
        self.save.active_save_slot = 1
        with patch.object(self.save, "autosave_active_slot") as auto, patch.object(save_manager, "_write_slot") as write:
            self.register()
            auto.assert_not_called()
            write.assert_not_called()
        self.assertFalse(save_manager.get_save_path(1).exists())
        self.assertEqual(save_manager.get_save_path(3).read_bytes(), before)
        self.assertEqual(self.archive.unlocked(), {"water_world"})

    def test_ending_and_archive_layout(self):
        self.assertEqual(len(ENDINGS), 6)
        self.assertEqual(ENDINGS["water_world"]["art"], ROOT + "木筏出海與結局背景.png")
        for size in SIZES:
            screen = pygame.Surface(size)
            self.g.unlocked_endings = set()
            self.assertEqual(set(self.ui.draw_ending_codex_screen(screen, self.g, (0, 0))), {"back"})
            self.g.unlocked_endings = set(ENDINGS)
            buttons = self.ui.draw_ending_codex_screen(screen, self.g, (0, 0))
            self.assertEqual(set(buttons), {"back", *ENDINGS})
            for from_codex in (True, False):
                buttons = self.ui.draw_good_end_01(screen, (0, 0), "water_world", from_codex=from_codex)
                self.assertEqual(set(buttons), {"menu"})
                self.assertTrue(all(screen.get_rect().contains(rect) for rect in buttons.values()))

    def test_trial_presets(self):
        place = flow.home_function("place_player_on_space_change", {})
        self.save.active_save_slot = 1
        for gm in (True, False):
            for suffix in ("entrance", "inspect", "arrival", "surge", "sea", "ending"):
                self.f.ui.close()
                self.assertTrue(self.dev.apply_preset("egg_water_" + suffix, gm=gm))
                place("D2", None, self.maps, self.p, self.v, self.c, set())
                if suffix == "ending":
                    self.assertEqual((self.g.game_state, self.g.current_scene), (SUCCESS, END))
                    self.register(trial=gm)
                elif suffix == "entrance":
                    self.assertEqual(self.target()["id"], FILTER)
                elif suffix == "inspect":
                    self.assertEqual(self.f.ui.mode, "water_filter")
                else:
                    self.assertEqual(self.story.water.shot, suffix)
                self.assertTrue(self.g.egg_save_locked)
                self.assertFalse(self.g.has_event("ending_water_world"))
                self.assertFalse(self.save.autosave_active_slot((800, 600)))
                self.assertEqual(list(self.folder.iterdir()), [])
