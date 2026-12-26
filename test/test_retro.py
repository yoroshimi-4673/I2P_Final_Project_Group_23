"""第一顆彩蛋的正式跨房、導航與存檔回歸。"""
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
from game_states import DIALOGUE
from managers import save_manager
from managers.interaction_target_manager import InteractionTargetManager, pixel_revealed
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow
from ui.codex_ui import CodexUI
from ui.terminal_readings import terminal_readings

HALL, ROOM, CREDITS = "CH2_CORRIDOR", "CH2_RETRO", "CH2_RETRO_CREDITS"
DOOR, GATE, PIXEL = "ch2_retro_door", "ch2_retro_gate", "ch2_retro_pixel"
FOUND, BADGE = "retro_pixel_found", "ch2_first_easter_egg"


class RetroTests(unittest.TestCase):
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
        self.g, self.ui = f.game, f.game_ui
        self.maps = MapManager(f.layout, self.ui, self.g)
        self.targets = InteractionTargetManager(f.layout, self.ui, self.g)
        self.p = Player(0, 0, speed=200, sprite_path="assets/素材庫/角色/main_character.png", visual_scale=1.5)
        self.nav = NavigationController(PathfindingManager(self.ui), self.p, self.g, self.targets, f.interaction)
        self.place = flow.home_function("place_player_on_space_change", {})
        self.dev = DeveloperController(self.g, f.story, f.interaction, enabled=True)
        self.g.chapter = 2
        self.g.current_scene = "scene_09_corridor"
        self.g.enter_space(HALL)
        self.spawn()

    def spawn(self):
        self.v = self.ui.get_space_viewport_surface(self.f.screen)
        self.place(self.g.current_space, None, self.maps, self.p, self.v, self.f.interaction, set())
        self.refresh()
        self.assertTrue(self.p.is_footprint_walkable(self.p.rect.center, self.walls, self.poly))
        self.assertEqual(self.p.pixel_style, self.g.current_space in (ROOM, CREDITS))

    def refresh(self):
        data = self.maps.build_space_runtime_data(self.g.current_space, self.v)
        self.walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
        self.poly = data["walkable_polygon"]
        self.objects, self.areas = data["object_rects"], data["interaction_rects"]

    def mouse(self, key):
        screen = self.f.screen
        click = flow.home_function("handle_exploration_click", dict(
            space_hud_buttons={}, game_ui=self.ui, navigation_controller=self.nav,
            handle_hotbar_click=lambda *_: False, can_navigate_scene=lambda: True))
        click(self.ui.viewport_to_screen(self.objects[key].center, screen), screen, self.walls,
              self.poly, self.objects, self.areas, None, False)
        for _ in range(600):
            if not self.nav.pending_interaction:
                return
            self.nav.update_player(1/60, set(), self.walls, self.poly, self.v, self.objects, self.areas)
            self.assertTrue(self.p.is_footprint_walkable(self.p.rect.center, self.walls, self.poly))
        self.fail(key)

    def enter(self, key, room, center, direction):
        self.approach_door() if key == DOOR else self.mouse(key)
        self.f.click("enter")
        self.assertEqual(self.g.current_space, room)
        self.spawn()
        self.assertEqual(self.p.rect.center, self.ui.base_to_viewport(center, self.v))
        self.assertEqual(self.p.direction, direction)

    def capture(self, name, codex=None):
        screen = self.f.screen
        screen.fill("black")
        with patch.object(self.ui, "draw_asset", wraps=self.ui.draw_asset) as draw:
            self.ui.draw_space(self.v, self.g, (-1, -1))
            if self.g.current_space == ROOM:
                gate = "訊號門_解鎖.png" if self.g.has_event(FOUND) else "訊號門_上鎖.png"
                self.assertTrue(any(str(call.args[1]).endswith(gate) for call in draw.call_args_list))
        self.ui.draw_interaction_markers(self.v, self.g, self.objects, self.p, self.areas)
        self.p.draw(self.v)
        self.ui.draw_space_hud(screen, self.g)
        if self.f.ui.is_open():
            self.f.ui.draw(screen, (-1, -1))
        if codex:
            codex.draw(screen, self.g, (-1, -1))
        if os.getenv("RETRO_SCREENSHOTS") and screen.get_width() == 1200:
            pygame.image.save(screen, Path(os.environ["RETRO_SCREENSHOTS"]) / (name + ".png"))

    def approach_door(self):
        self.maps.place_player(self.p, HALL, self.v, entry_object_id=DOOR)
        self.mouse(DOOR)
        self.assertTrue(self.f.ui.is_open())

    def approach(self, distance=32):
        self.p.rect.center = self.ui.base_to_viewport((199 + distance, 113), self.v)
        self.p.position.update(self.p.rect.topleft)
        return self.targets.get_interaction_target(self.p, ROOM, self.objects, self.areas, self.v)

    def test_mouse_roundtrip(self):
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            with self.subTest(size=size):
                self.g.reset_game()
                self.g.chapter = 2
                self.g.enter_space(HALL)
                self.f.ui.close()
                self.f.screen = pygame.Surface(size)
                self.spawn()
                normal = self.p.rect.size
                self.capture("01-door")
                self.enter(DOOR, ROOM, (128, 313), 1)
                self.assertEqual(terminal_readings(self.g), {})
                self.capture("02-room")
                self.assertEqual(len(self.walls), 5)
                for obstacle in self.walls:
                    wall = getattr(obstacle, "bounds", obstacle)
                    self.assertFalse(self.p.is_footprint_walkable(
                        (wall.centerx, wall.centery - self.p.rect.height // 2 + 2), self.walls, self.poly))
                self.mouse(PIXEL)
                self.assertFalse(self.p.path_points)
                self.assertFalse(self.g.has_event(FOUND))
                self.mouse("ch2_retro_hint")
                self.assertEqual(self.f.ui.result["description"], "畫面上少了一個像素。再看一眼上排牆後的暗角。")
                self.f.click("back")
                self.mouse(GATE)
                self.assertEqual(self.f.ui.result["status"], "door_locked")
                self.assertNotIn("enter", self.f.ui.draw(self.f.screen, (-1, -1)))
                self.assertEqual(self.f.ui.result["description"], "門上的圖案缺了一小格。先找回那一點訊號。")
                self.capture("04-locked")
                self.f.click("close")
                self.assertIsNone(self.approach(51))
                self.assertEqual(self.approach(45)["id"], PIXEL)
                self.assertIsNone(self.approach(52))
                self.approach()
                self.capture("03-near")
                direction = self.p.direction
                self.mouse(PIXEL)
                self.assertEqual(direction, self.p.direction)
                self.assertTrue(self.g.has_event(FOUND))
                self.assertFalse(self.g.add_item(PIXEL))
                self.assertNotIn(PIXEL, self.g.discovered_items)
                self.refresh()
                self.assertNotIn(PIXEL, self.objects)
                self.capture("05-unlocked")
                self.enter(GATE, CREDITS, (136, 345), 1)
                self.assertEqual(self.f.ui.notification["sound_event"], "achievement_unlocked")
                self.capture("07-achievement")
                self.f.click("ok")
                self.capture("06-credits")
                self.assertTrue(self.g.has_item(BADGE))
                codex = CodexUI(self.ui, flow.load_data("codex"), self.f.objects)
                codex.select_chapter("chapter_2")
                self.assertTrue(codex.is_unlocked(self.g, BADGE))
                codex.right_scroll_y = -1000
                self.assertIn(BADGE, codex.draw(self.f.screen, self.g, (-1, -1))["items"])
                codex.select_item(BADGE)
                self.capture("08-codex", codex)
                HotbarController(self.g, self.ui, self.f.ui, self.f.interaction).open_item(BADGE)
                self.f.click("close")
                for repeat in (True, False):
                    self.enter("ch2_retro_credits_exit", ROOM, (638, 126), 3)
                    if repeat:
                        self.enter(GATE, CREDITS, (136, 345), 1)
                        self.assertFalse(self.f.ui.is_open())
                        self.assertEqual(self.g.inventory.count(BADGE), 1)
                self.enter("ch2_retro_exit", HALL, (555, 79), 3)
                self.assertEqual(normal, self.p.rect.size)
                self.capture("09-return")

    def test_keyboard_reveal_and_animation(self):
        self.approach_door()
        self.f.click("enter")
        self.spawn()
        for direction, key in enumerate((pygame.K_s, pygame.K_d, pygame.K_w, pygame.K_a)):
            frames = []
            for _ in range(4):
                self.nav.update_player(.11, {key}, self.walls, self.poly, self.v, self.objects, self.areas)
                frames.append(self.p.frame_index)
                self.assertEqual(self.p.direction, direction)
            self.assertEqual(frames, [1, 2, 3, 0])
        self.assertFalse(self.f.interaction.open_object(PIXEL, self.p, self.v))
        target = self.approach()
        self.assertTrue(pixel_revealed(self.g, self.p, self.v))
        self.assertFalse(self.g.has_event(FOUND))
        self.assertTrue(self.f.interaction.open_object(target["id"], self.p, self.v))
        self.assertFalse(self.f.interaction.open_object(PIXEL, self.p, self.v))
        self.assertEqual(self.ui.get_space_objective_text(self.g), "調查像素房右上角的訊號門，進入隱藏房間。")

    def test_demo_and_trials(self):
        self.approach_door()
        self.f.click("enter")
        self.spawn()
        self.f.open(GATE)
        # 即使傳入殘留的進入按鈕，也須再次核對前置事件。
        self.f.interaction.handle_click({"enter": pygame.Rect(0, 0, 20, 20)}, (5, 5))
        self.assertEqual(self.g.current_space, ROOM)
        self.g.enter_space(HALL)
        self.g.demo_mode = True
        self.refresh()
        self.assertNotIn(DOOR, self.objects)
        self.assertFalse(self.f.interaction.open_object(DOOR))
        self.g.enter_space(ROOM)
        self.assertEqual(self.g.current_space, HALL)
        self.assertFalse(self.g.grant_achievement(BADGE))
        self.assertFalse(self.dev.apply_preset("egg_retro_credits", gm=True))
        self.g.demo_mode = False
        self.g.enter_space(CREDITS)
        self.assertEqual(self.g.current_space, HALL)
        for gm in (False, True):
            for suffix, room in (("entrance", HALL), ("unsolved", ROOM), ("solved", ROOM), ("credits", CREDITS)):
                self.f.ui.close()
                self.assertTrue(self.dev.apply_preset("egg_retro_" + suffix, gm=gm))
                self.assertFalse(self.g.has_item(BADGE))
                self.spawn()
                self.assertEqual(self.g.current_space, room)
                self.assertEqual(self.g.has_event(FOUND), suffix in ("solved", "credits"))
                self.assertEqual(self.g.has_item(BADGE), room == CREDITS)
                self.assertTrue(self.g.egg_save_locked and self.g.chapter3_trial)
                with self.assertRaises(ValueError):
                    save_manager.save_game(self.g, 1)

    def test_slots_and_legacy(self):
        directory = Path(gettempdir()) / ("retro-" + uuid4().hex)
        directory.mkdir()
        self.addCleanup(directory.rmdir)
        with patch.object(save_manager, "SAVE_DIR", directory):
            for slot in (1, 2):
                self.addCleanup(save_manager.get_save_path(slot).unlink, missing_ok=True)
            g, f = self.g, self.f
            save_manager.save_game(g, 2, self.p)
            for key, room, solved, owned in ((DOOR, ROOM, False, False), (PIXEL, ROOM, True, False),
                                              (GATE, CREDITS, True, True),
                                              ("ch2_retro_credits_exit", ROOM, True, True),
                                              ("ch2_retro_exit", HALL, True, True)):
                if key == PIXEL:
                    self.approach()
                    self.mouse(PIXEL)
                else:
                    self.approach_door() if key == DOOR else f.open(key)
                    f.click("enter")
                    self.spawn()
                    if f.ui.is_open():
                        f.click("ok")
                g.complete_event("t0_unlocked")
                self.assertFalse(g.egg_save_locked)
                state = self.p.rect.copy(), self.p.direction
                save_manager.save_game(g, 1, self.p)
                for slot in (2, 1):
                    self.assertTrue(save_manager.load_game(g, slot, self.p))
                    self.maps.restore_player_size(self.p, g.current_space, self.v)
                    self.assertEqual(g.current_space, HALL if slot == 2 else room)
                    self.assertEqual(self.p.pixel_style, slot == 1 and room != HALL)
                    self.assertEqual(g.has_event(FOUND), slot == 1 and solved)
                    self.assertEqual(g.has_item(BADGE), slot == 1 and owned)
                    self.assertFalse(f.ui.is_open())
                self.assertTrue(g.has_event("t0_unlocked"))
                self.assertEqual((self.p.rect, self.p.direction), state)

    def test_both_eggs_through_chapter_three(self):
        f, g = self.f, self.g
        original = f.open

        def explore(key):
            if key == "t0_height_marks":
                original("t0_wardrobe")
                for action in ("t0_nailong_plush", "ok", "ok", "close"):
                    f.click(action)
            if key == "door_t7" and g.has_event("t0_completed") and not g.has_event(FOUND):
                for door in (DOOR, GATE, "ch2_retro_credits_exit", "ch2_retro_exit"):
                    self.approach_door() if door == DOOR else original(door)
                    f.click("enter")
                    self.spawn()
                    if door == DOOR:
                        self.approach()
                        self.mouse(PIXEL)
                    elif door == GATE:
                        f.click("ok")
            original(key)

        f.open = explore
        f.story.start_chapter2()
        f.play_chapter2_to_anchor()
        f.open("door_d")
        f.click("enter")
        for _ in range(12):
            if g.game_state != DIALOGUE or g.current_scene == "scene_15":
                break
            f.read_current_dialogue()
        self.assertTrue(g.has_event("chapter_2_completed"))
        self.assertEqual(g.current_scene, "scene_15")
        f.read_current_dialogue()
        self.assertEqual(g.current_space, "D1")
        for key in ("t0_nailong_plush", "t0_nailong_badge", BADGE):
            self.assertTrue(g.has_item(key))
            self.assertTrue(g.has_discovered_item(key))
