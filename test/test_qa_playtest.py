"""第十四批人工驗收問題的功能回歸。"""
import unittest
from unittest.mock import Mock, patch

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.hotbar_controller import HotbarController
from controllers.navigation_controller import NavigationController
from story.chapter4_story import B_ACTIVITIES
from mechanisms.chapter3.counting_game import CountingGame
from mechanisms.chapter4.day_cycle import ACTIVITIES
from mechanisms.chapter4.echo_branch import ROOMS
from managers.interaction_target_manager import InteractionTargetManager
from managers.map_manager import MapManager
from mechanisms.chapter4.memory_doors import MEMORIES
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow
from test.test_chapter4_echo import ROOM_PRESETS

pygame = flow.pygame
SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))
ROOM_SOURCES = dict(zip(ROOMS, ("CH2_CORRIDOR", "T3", "T0", "T7", "D1", "D2", "D3", "C4_LAB")))


class PlaytestRegression(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        pygame.font.init()
        self.addCleanup(pygame.quit)
        self.f = f = flow.Chapter2FlowTests()
        f.screen = pygame.display.set_mode((800, 600))
        f.setUp()
        self.game, self.ui = f.game, f.game_ui

    def test_hotbar_navigation_view_buttons_and_mutation(self):
        detail = Mock(objects={})
        hotbar = HotbarController(self.game, self.ui, detail, Mock())
        click = flow.home_function("handle_hotbar_click", {
            "hotbar_controller": hotbar, "navigation_controller": Mock(),
        })

        def key(code):
            hotbar.handle_key(pygame.event.Event(pygame.KEYDOWN, key=code))

        for size in SIZES:
            screen = pygame.Surface(size)
            for total in (0, 1, 5, 6, 10, 20):
                with self.subTest(size=size, total=total):
                    self.game.inventory[:] = [f"clue_{i}" for i in range(total)]
                    hotbar.reset()
                    data = self.ui.draw_hotbar(screen, self.game, 0, 0, (-1, -1))
                    self.assertEqual(len(data["slots"]), 5)
                    self.assertTrue(all(self.ui.get_sidebar_rect(screen).contains(rect) for rect in data["slots"]))
                    self.assertEqual(bool(data["right"]), total > 5)
                    self.assertFalse(data["left"])
                    self.assertNotIn("inspect", data)
                    self.assertEqual(data["visible_items"], list(reversed(self.game.inventory))[:5])
                    if not total:
                        self.assertIsNone(hotbar.get_selected_item())
                        continue
                    for item in reversed(self.game.inventory):
                        key(pygame.K_RETURN)
                        detail.open_object.assert_called_with(item)
                        hotbar.handle_wheel(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
                    self.assertEqual(hotbar.offset, max(0, total - 5))
                    for _ in range(total):
                        key(pygame.K_LEFT)
                    self.assertEqual(hotbar.offset, 0)
                    self.assertEqual(hotbar.get_selected_item(), self.game.inventory[-1])
                    if total > 5:
                        self.assertTrue(click(data, data["right"].center))
                        self.assertEqual(hotbar.offset, 1)
                        key(pygame.K_5)
                        self.assertEqual(hotbar.get_selected_item(), self.game.inventory[-6])
                        new_data = self.ui.draw_hotbar(screen, self.game, hotbar.selected_slot, hotbar.offset, (-1, -1))
                        self.assertTrue(click(new_data, new_data["left"].center))
                    hotbar.handle_wheel(pygame.event.Event(pygame.MOUSEWHEEL, y=-200))
                    selected = hotbar.get_selected_item()
                    self.game.inventory.append("newest")
                    self.assertEqual(hotbar.get_selected_item(), selected)
                    self.game.inventory.remove(selected)
                    self.assertNotEqual(hotbar.get_selected_item(), selected)
                    hotbar.handle_wheel(pygame.event.Event(pygame.MOUSEWHEEL, y=200))
                    self.assertEqual(hotbar.get_selected_item(), "newest")

    def test_echo_decorations_and_navigation_at_supported_sizes(self):
        f = self.f
        managers = MapManager(f.layout, self.ui, self.game)
        targets = InteractionTargetManager(f.layout, self.ui, self.game)
        dev = DeveloperController(self.game, f.story, f.interaction, enabled=True)
        player = Player(0, 0)
        nav = NavigationController(PathfindingManager(self.ui), player, self.game, targets, f.interaction)
        for room, preset in zip(ROOMS, ROOM_PRESETS, strict=True):
            f.ui.close()
            self.assertTrue(dev.apply_preset("chapter4_echo_" + preset, gm=True))
            config = f.layout["spaces"][room]
            source = f.layout["spaces"][ROOM_SOURCES[room]]
            # FLOWER objects belong only to the time rooms, outside the original echo layout.
            new_objects = {
                "E2_PAST": {"t3_calendar", "t3_curtain", "t3_pot", "watering_can"},
                "E2_NOW": {"t0_calendar", "t0_curtain", "t0_pot"},
                "E2_FUTURE": {"t7_curtain", "t7_pot"},
            }.get(room, set())
            self.assertTrue(new_objects.isdisjoint(config["objects"]))
            furniture = set(source["objects"]) - new_objects
            self.assertTrue(all(config["objects"][obj]["interactive"] is False for obj in furniture))
            sample = next(iter(furniture))
            items, puzzles = self.game.inventory[:], self.game.solved_puzzles[:]
            self.assertFalse(f.interaction.open_object(sample))
            self.assertEqual((self.game.inventory, self.game.solved_puzzles), (items, puzzles))
            if room in ("E2_PAST", "E2_NOW", "E2_FUTURE"):
                for name, box in source["collision_zones"].items():
                    restored = config["collision_zones"][name]
                    x = 800 - box["x"] - box["width"] if room == "E2_NOW" else box["x"]
                    self.assertEqual((restored["x"], restored["y"], restored["width"], restored["height"]),
                                     (x, box["y"], box["width"], box["height"]))
            for size in SIZES:
                viewport = self.ui.get_space_viewport_surface(pygame.Surface(size))
                runtime = managers.build_space_runtime_data(room, viewport)
                objects, regions = runtime["object_rects"], runtime["interaction_rects"]
                walls = list(runtime["collision_rects"].values())
                polygon = runtime["walkable_polygon"]
                self.assertEqual(set(objects), set(ROOMS[room]))
                self.assertTrue(furniture.isdisjoint(regions))
                fake = {sample: self.ui.scale_rect(viewport, config["objects"][sample])}
                self.assertIsNone(targets.get_available_target(room, sample, fake, fake))
                with self.subTest(room=room, size=size):
                    for entry in (None, *config.get("entry_spawns", {})):
                        managers.place_player(player, room, viewport, entry_object_id=entry)
                        self.assertEqual(player.rect.size, managers.get_player_size(
                            viewport, dict(width=80, height=100 if room.startswith("E2") else 96, x=0, y=0)))
                        self.assertTrue(player.is_footprint_walkable(player.rect.center, walls, polygon), entry)
                    if room in ("E2_PAST", "E2_NOW", "E2_FUTURE"):
                        bed = next(rect for key, rect in runtime["collision_rects"].items()
                                   if "bed_body" in key)
                        blocked = (bed.centerx, bed.centery - player.rect.height // 2 + 3)
                        self.assertTrue(player.is_footprint_walkable(blocked, [], polygon))
                        self.assertFalse(player.is_footprint_walkable(blocked, walls, polygon))
                    for obj in ROOMS[room]:
                        managers.place_player(player, room, viewport)
                        nav.navigate_to_click(objects[obj].center, viewport, walls, polygon, objects, regions)
                        for _ in range(600):
                            if nav.pending_interaction is None:
                                break
                            nav.update_player(1 / 60, set(), walls, polygon, viewport, objects, regions)
                        self.assertEqual(f.ui.current_object_id, obj)
                        f.ui.close()

    def test_memory_projection_draws_all_source_furniture(self):
        for size in SIZES:
            screen = pygame.Surface(size)
            for memory, room in zip(MEMORIES, ("T3", "T0", "T7"), strict=True):
                config = self.f.layout["spaces"][room]
                _, scene = MEMORIES[memory]
                with patch.object(self.ui, "draw_asset", wraps=self.ui.draw_asset) as asset, \
                        patch.object(self.ui, "draw_background_asset", wraps=self.ui.draw_background_asset) as bg:
                    self.ui.draw_memory_scene(screen, self.game, scene)
                self.assertEqual(bg.call_args.args[1], config["background"].get("open_asset", config["background"]["asset"]))
                expected = [obj["asset"] for k, obj in config["objects"].items()
                            if k not in {"t0_pot", "t3_pot", "t7_pot", "t0_calendar", "t3_calendar", "watering_can", "t0_curtain", "t3_curtain", "t7_curtain"} and obj.get("asset") and not obj.get("visible_after_event")]
                self.assertEqual([call.args[1] for call in asset.call_args_list[:len(expected)]], expected)
                self.assertFalse(self.f.ui.is_open())
        self.assertFalse(self.game.story_events)

    def test_counting_content_controls_and_chapter4_ward_map(self):
        maps = MapManager(self.f.layout, self.ui, self.game)
        layout = maps.get_space_layout("C4_WARD")
        official = "assets/素材庫/第四章/原始場景/三〇七病房_探索地圖.png"
        self.assertEqual(layout["background"]["asset"], official)
        self.assertIsNotNone(self.ui.load_image(official))
        dev = DeveloperController(self.game, self.f.story, self.f.interaction, enabled=True)
        targets = InteractionTargetManager(self.f.layout, self.ui, self.game)
        for size in SIZES:
            screen = pygame.Surface(size)
            counting = CountingGame()
            buttons = self.ui.draw_counting_game(screen, (-1, -1), counting)
            self.assertEqual(set(buttons), {1, 2, 3, "hint"})
            self.assertEqual(len({buttons[i].width for i in (1, 2, 3)}), 1)
            self.assertTrue(all(screen.get_rect().contains(box) for box in buttons.values()))
            self.assertEqual(counting.upcoming[:3], [86, 88, 89])
            counting.submit(3)
            self.assertEqual(self.ui.draw_counting_game(screen, (-1, -1), counting), {})
            self.assertEqual(set(self.ui.draw_counting_game(
                screen, (-1, -1), CountingGame(100, phase="failed"))), {"retry"})
            for room in ("C4_WARD", "C4_LAB", "C4_ZERO"):
                viewport = self.ui.get_space_viewport_surface(screen)
                runtime = maps.build_space_runtime_data(room, viewport)
                player = Player(0, 0)
                maps.place_player(player, room, viewport)
                feet = player.rect.midbottom
                player.set_geometry_size((20, 25))
                player.rect.midbottom = feet
                maps.restore_player_size(player, room, viewport)
                self.assertEqual(player.rect.midbottom, feet)
                self.assertTrue(player.is_footprint_walkable(
                    player.rect.center, list(runtime["collision_rects"].values()), runtime["walkable_polygon"]))
                if room == "C4_WARD":
                    self.assertEqual(set(runtime["interaction_rects"]), set(ACTIVITIES))
                    nav = NavigationController(
                        PathfindingManager(self.ui), player, self.game, targets, self.f.interaction,
                    )
                    objects, regions = runtime["object_rects"], runtime["interaction_rects"]
                    walls = [*runtime["collision_rects"].values(), *runtime["collision_polygons"].values()]
                    polygon = runtime["walkable_polygon"]
                    for obj, stage in zip(ACTIVITIES, ("morning", "lunch", "draw", "diary"), strict=True):
                        dev.apply_preset("chapter4_b_" + stage)
                        maps.place_player(player, room, viewport)
                        nav.navigate_to_click(objects[obj].center, viewport, walls, polygon, objects, regions)
                        for _ in range(600):
                            if nav.pending_interaction is None:
                                break
                            nav.update_player(1 / 60, set(), walls, polygon, viewport, objects, regions)
                        self.assertEqual(self.game.current_scene, B_ACTIVITIES[obj])

    def test_ward_polygon_obstacles_block_feet_along_their_edges(self):
        maps = MapManager(self.f.layout, self.ui, self.game)
        screen = pygame.Surface((800, 600))
        runtime = maps.build_space_runtime_data("C4_WARD", screen)
        cart = runtime["collision_polygons"]["meal_cart"]
        door = runtime["collision_polygons"]["right_door"]
        self.assertTrue(cart.colliderect(pygame.Rect(655, 280, 8, 8)))
        self.assertFalse(cart.colliderect(pygame.Rect(596, 284, 8, 6)))
        self.assertTrue(door.colliderect(pygame.Rect(756, 260, 6, 8)))
        self.assertFalse(door.colliderect(pygame.Rect(752, 338, 3, 5)))
        player = Player(620, 310)
        player.set_geometry_size((60, 72))
        # 大幅移動仍須在餐車邊緣停住
        player.move_y(-145, [cart], runtime["walkable_polygon"])
        self.assertGreater(player.rect.y, 165)
        self.assertFalse(cart.colliderect(player.get_collision_rect()))

    def test_related_presets_apply_in_f8_mode(self):
        dev = DeveloperController(self.game, self.f.story, self.f.interaction, enabled=True)
        for category, presets in DEV_PRESETS.items():
            if not category.startswith("Chapter 4"):
                continue
            for preset, _ in presets:
                with self.subTest(preset=preset):
                    self.assertTrue(dev.apply_preset(preset))
                    self.assertTrue(self.game.chapter3_trial)

    def test_named_background_prompt_and_inert_decoration(self):
        self.game.enter_space("D1")
        spy = Mock(wraps=self.ui.font_small)
        prompt = flow.home_function("draw_interaction_prompt", {
            "pygame": pygame, "objects": self.f.objects, "ui_layout": self.f.layout,
            "game": self.game, "game_ui": Mock(font_small=spy), "player": Player(100, 100),
        })
        prompt(self.f.screen, {"id": "d_sink"})
        self.assertEqual(spy.render.call_args.args[0], "[E] 互動：" + self.f.objects["d_sink"]["name"])
        spy.reset_mock()
        self.game.enter_space("E3_WARD")
        prompt(self.f.screen, {"id": "d_sink"})
        spy.render.assert_not_called()
