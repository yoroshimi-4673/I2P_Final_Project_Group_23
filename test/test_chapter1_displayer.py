"""機台圖片檢視、縮放及新舊密碼回歸測試。"""
from unittest import TestCase
from unittest.mock import patch

from controllers.navigation_controller import NavigationController
from managers import save_manager
from managers.game_manager import GameManager
from managers.interaction_target_manager import InteractionTargetManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow

pygame = flow.pygame
ASSETS = "assets/素材庫/第一章/空間A/"


class Chapter1DisplayerTests(TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()

    def test_assets_and_object_definition(self):
        f = self.f
        for name, size in (("displayer.png", (145, 161)), ("displayer_layout.png", (1352, 814))):
            self.assertEqual(f.game_ui.load_image(ASSETS + name).get_size(), size)
        obj = f.objects["a_displayer"]
        self.assertEqual((obj["name"], obj["type"], obj["space"]), ("機台", "inspectable", "A"))
        self.assertEqual(obj["ui_asset"], ASSETS + "displayer_layout.png")
        levels = f.game_ui.levels
        self.assertEqual([room for room, level in levels.items()
                          if "a_displayer" in level.get("objects", [])], ["A"])

    def test_background_prop_uses_verified_geometry_without_collision(self):
        f = self.f
        f.game.enter_space("A")
        room = f.layout["spaces"]["A"]
        entry = room["objects"]["a_displayer"]
        self.assertEqual(entry["asset"], ASSETS + "displayer.png")
        self.assertEqual(entry["render_mode"], "background")
        maps = MapManager(f.layout, f.game_ui, f.game)
        runtime = maps.build_space_runtime_data("A", self.screen)
        self.assertEqual(runtime["object_rects"]["a_displayer"], pygame.Rect(342, 53, 113, 53))
        self.assertEqual(runtime["interaction_rects"]["a_displayer"], pygame.Rect(322, 33, 153, 93))
        self.assertFalse(any(zone.get("interaction_object") == "a_displayer"
                             for zone in room.get("collision_zones", {}).values()))
        self.assertTrue(runtime["collision_rects"])
        with patch.object(f.game_ui, "draw_asset", wraps=f.game_ui.draw_asset) as draw:
            f.game_ui.draw_space(self.screen, f.game, (-1, -1))
        self.assertIn(ASSETS + "displayer.png", [call.args[1] for call in draw.call_args_list])

    def test_mouse_navigation_reaches_legal_e_interaction_at_four_sizes(self):
        f = self.f
        f.game.enter_space("A")
        maps = MapManager(f.layout, f.game_ui, f.game)
        targets = InteractionTargetManager(f.layout, f.game_ui, f.game)
        pathfinding = PathfindingManager(f.game_ui)
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            with self.subTest(size=size):
                viewport = f.game_ui.get_space_viewport_surface(pygame.Surface(size))
                player = Player(0, 0)
                maps.place_player(player, "A", viewport)
                data = maps.build_space_runtime_data("A", viewport)
                objects, interactions = data["object_rects"], data["interaction_rects"]
                obstacles = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
                polygon = data["walkable_polygon"]
                self.assertFalse(any(interactions["a_displayer"].colliderect(rect)
                                     for key, rect in interactions.items() if key != "a_displayer"))
                navigator = NavigationController(pathfinding, player, f.game, targets, f.interaction)
                navigator.navigate_to_click(objects["a_displayer"].center, viewport, obstacles,
                                            polygon, objects, interactions)
                self.assertEqual(navigator.pending_interaction, ("A", "a_displayer"))
                for _ in range(240):
                    navigator.update_player(1 / 60, set(), obstacles, polygon,
                                            viewport, objects, interactions)
                    if f.ui.is_open():
                        break
                self.assertEqual(f.ui.current_object_id, "a_displayer")
                self.assertIsNone(navigator.pending_interaction)
                self.assertTrue(player.is_footprint_walkable(player.rect.center, obstacles, polygon))
                original = (player.rect.topleft, player.direction)
                f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
                # 取同一鄰近目標重現正式的鍵盤互動
                nearest = targets.get_interaction_target(player, "A", objects, interactions, viewport)
                self.assertEqual(nearest["id"], "a_displayer")
                f.open(nearest["id"])
                self.assertEqual((player.rect.topleft, player.direction), original)
                self.assertEqual(f.game.current_space, "A")
                f.ui.close()

    def test_image_fit_and_back_hitbox_at_four_sizes(self):
        f = self.f
        f.game.enter_space("A")
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            with self.subTest(size=size):
                screen = pygame.Surface(size)
                f.open("a_displayer")
                with patch.object(f.game_ui, "draw_asset", wraps=f.game_ui.draw_asset) as draw:
                    buttons = f.ui.draw(screen, (0, 0))
                self.assertEqual(len(draw.call_args_list), 1)
                _, asset, picture = draw.call_args.args
                back = buttons["back"]
                self.assertEqual(asset, ASSETS + "displayer_layout.png")
                self.assertTrue(screen.get_rect().contains(picture))
                self.assertTrue(screen.get_rect().contains(back))
                self.assertAlmostEqual(picture.width, picture.height * 1352 / 814, delta=1)
                self.assertEqual(picture.centerx, back.centerx)
                self.assertLess(picture.bottom, back.top)
                f.interaction.handle_click(buttons, picture.center)
                self.assertTrue(f.ui.is_open())
                f.interaction.handle_click(buttons, back.center)
                self.assertFalse(f.ui.is_open())
        f.open("a_displayer")
        f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertFalse(f.ui.is_open())
        self.assertEqual(f.game.current_space, "A")
        self.assertEqual(f.game.inventory, [])
        self.assertEqual(f.game.discovered_items, [])
        self.assertEqual(f.game.puzzle_attempts, {})

    def test_old_answers_are_rejected_then_new_answer_grants_photo(self):
        f = self.f
        f.game.enter_space("C")
        f.open("exit_door")
        for remaining, answer in ((2, "100101"), (1, "111011")):
            for digit in answer:
                f.click(digit)
            self.assertEqual(f.ui.mode, "message")
            self.assertEqual(f.manager.get_remaining_attempts("chapter1_password"), remaining)
            f.click("ok")
        decimal = int(((3 * 0.5) + 7) * 8 - 7)
        self.assertEqual(decimal, 61)
        self.assertEqual(format(decimal, "06b"), "111101")
        for digit in format(decimal, "06b"):
            f.click(digit)
        f.advance_puzzle_success("chapter1_password")
        self.assertEqual(f.ui.notification["item_id"], "photo_1")
        self.assertTrue(f.game.has_event("chapter1_password_solved"))
        self.assertFalse(f.game.is_object_inspected("a_displayer"))

    def test_saved_password_progress_and_attempts_survive_answer_change(self):
        f = self.f
        for solved, completed_event in ((True, False), (False, True), (False, False)):
            with self.subTest(solved=solved, completed_event=completed_event):
                game = GameManager()
                payload = {
                    "current_space": "C",
                    "game_state": "space",
                    "inventory": ["photo_1"] if solved or completed_event else [],
                    "puzzle_attempts": {"chapter1_password": 1},
                    "solved_puzzles": ["chapter1_password"] if solved else [],
                    "story_events": ["chapter1_password_solved"] if completed_event else [],
                }
                with patch.object(save_manager, "_read_slot", return_value=payload):
                    self.assertTrue(save_manager.load_game(game, 1))
                f.build(game)
                f.open("exit_door")
                self.assertEqual(game.has_item("photo_1"), solved or completed_event)
                self.assertEqual(f.ui.mode, "door" if solved or completed_event else "password")
                self.assertEqual(f.manager.get_remaining_attempts("chapter1_password"), 1)
