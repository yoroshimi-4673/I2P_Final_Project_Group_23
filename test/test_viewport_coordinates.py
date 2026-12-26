import unittest
from unittest.mock import Mock

from game_states import CHOICE, DIALOGUE, PASSWORD, SPACE
from managers.game_manager import GameManager
from managers.map_manager import MapManager
from player import Player
from test.test_chapter2_flow import home_function, load_data, pygame
from ui.game_ui import GameUI


class ViewportCoordinateTests(unittest.TestCase):
    SIZES = ((640, 480), (800, 600), (1200, 900), (1600, 1200))

    def setUp(self):
        pygame.font.init()
        pygame.display.init()
        self.addCleanup(pygame.quit)
        self.screen = pygame.display.set_mode((800, 600))
        layout = load_data("ui_layout")
        self.game_ui = GameUI(layout, load_data("levels"), load_data("objects"))
        self.game = GameManager()
        self.game.enter_space("A")
        self.maps = MapManager(layout, self.game_ui, self.game)
        self.player = Player(0, 0, speed=200)
        self.maps.place_player(self.player, "A", self.game_ui.get_space_viewport_surface(self.screen))
        self.navigation = Mock()
        self.state = {
            "pygame": pygame, "screen": self.screen, "screen_width": 800, "screen_height": 600,
            "game": self.game, "game_ui": self.game_ui, "map_manager": self.maps, "player": self.player,
            "last_player_space": "A", "navigation_controller": self.navigation,
            "reset_gameplay_ui": Mock(), "story_manager": Mock(), "dialogue_controller": Mock(),
            "PASSWORD": PASSWORD, "DIALOGUE": DIALOGUE, "CHOICE": CHOICE, "SPACE": SPACE, "UI_GAME": "game",
        }
        for name in ("scale_player_for_window",
                     "restore_loaded_session"):
            home_function(name, self.state)

    def change_surface(self, width, height):
        # 離屏幾何測試，不改變遊戲視窗。
        ui = self.game_ui
        old = ui.get_space_viewport_rect(self.state["screen"]).size
        self.state["screen"] = pygame.Surface((width, height))
        viewport = ui.get_space_viewport_surface(self.state["screen"])
        placed = self.game.current_space is not None
        self.state["scale_player_for_window"](old, viewport.get_size(), has_position=placed)
        if placed and old != viewport.get_size():
            self.maps.correct_resized_player(self.player, self.game.current_space, viewport, old[0])

    def test_exact_centered_subsurface_sidebar_and_coordinate_round_trips(self):
        ui = self.game_ui
        for size, expected in zip(self.SIZES, ((380, 285), (524, 393), (784, 588), (1048, 786))):
            with self.subTest(size=size):
                display = pygame.Surface(size)
                rect = ui.get_space_viewport_rect(display)
                available = ui.get_space_available_rect(size)
                viewport = ui.get_space_viewport_surface(display)
                self.assertEqual(rect.size, expected)
                self.assertEqual(rect.width * 3, rect.height * 4)
                self.assertTrue(available.contains(rect))
                self.assertEqual(rect.center, available.center)
                self.assertEqual(rect.width, 4 * min(available.width // 4, available.height // 3))
                self.assertIs(viewport.get_parent(), display)
                self.assertEqual(viewport.get_offset(), rect.topleft)
                sidebar = ui.get_sidebar_rect(display)
                self.assertEqual((sidebar.left, sidebar.top, sidebar.height),
                                 (available.right + available.left, available.top, available.height))
                for point in ((0, 0), (401, 301), (273, 517)):
                    local = ui.base_to_viewport(point, viewport)
                    screen = ui.viewport_to_screen(local, display)
                    self.assertEqual(ui.screen_to_viewport(screen, display), local)
                    base = ui.viewport_to_base(local, viewport)
                    for actual, expected_axis in zip(base, point):
                        self.assertAlmostEqual(actual, expected_axis, delta=2)
                for outside in ((0, 0), (rect.centerx, rect.top - 1), rect.topright, sidebar.center):
                    self.assertIsNone(ui.screen_to_viewport(outside, display))

    def test_outside_click_does_not_reach_navigation(self):
        self.state.update(space_hud_buttons={}, handle_hotbar_click=Mock(return_value=False),
                          can_navigate_scene=Mock(return_value=True))
        click = home_function("handle_exploration_click", self.state)
        rect = self.game_ui.get_space_viewport_rect(self.screen)
        for position in ((0, 0), (rect.centerx, rect.top - 1), rect.bottomleft):
            click(position, self.screen, [], [], {}, {}, None, False)
        self.navigation.navigate_to_click.assert_not_called()

    def test_repeated_resize_preserves_center_size_facing_and_map_collision_basis(self):
        ui = self.game_ui
        player = self.player
        original = player.rect.copy()
        player.direction = 3
        start = ui.get_space_viewport_rect(self.screen).size
        for size in self.SIZES * 3 + ((800, 600),):
            with self.subTest(size=size):
                self.change_surface(*size)
                viewport = ui.get_space_viewport_surface(self.state["screen"])
                runtime = self.maps.build_space_runtime_data("A", viewport)
                ratio = viewport.get_width() / start[0]
                self.assertAlmostEqual(player.speed, 200 * ratio)
                for current, old in zip(player.rect.center + player.rect.size, original.center + original.size):
                    self.assertAlmostEqual(current, old * ratio, delta=1)
                self.assertEqual(tuple(round(value) for value in player.position), player.rect.topleft)
                self.assertEqual(player.direction, 3)
                self.assertTrue(player.is_footprint_walkable(
                    player.rect.center, list(runtime["collision_rects"].values()), runtime["walkable_polygon"],
                ))
                self.assertTrue(viewport.get_rect().contains(player.get_collision_rect()))
        self.assertEqual(player.rect, original)
        self.navigation.cancel.assert_not_called()
        self.assertEqual(pygame.display.get_window_size(), (800, 600))

    def test_wasd_uses_same_map_distance_at_each_resolution(self):
        for size in self.SIZES:
            with self.subTest(size=size):
                self.change_surface(*size)
                viewport = self.game_ui.get_space_viewport_surface(self.state["screen"])
                self.maps.place_player(self.player, "A", viewport)
                runtime = self.maps.build_space_runtime_data("A", viewport)
                start = self.player.position.x
                self.player.update(0.04, {pygame.K_d}, list(runtime["collision_rects"].values()),
                                   *viewport.get_size(), runtime["walkable_polygon"])
                base_distance = (self.player.position.x - start) * 800 / viewport.get_width()
                self.assertAlmostEqual(base_distance, 8 * 800 / 524)
                self.assertEqual(self.player.direction, 1)

    def test_resize_keeps_edge_position_walkable_and_restores_original_center(self):
        player = self.player
        player.rect.center = (44, 306)
        player.position.update(player.rect.topleft)

        def assert_walkable():
            viewport = self.game_ui.get_space_viewport_surface(self.state["screen"])
            obstacles = list(self.maps.get_collision_rects("A", viewport).values())
            polygon = self.maps.get_walkable_polygon("A", viewport)
            self.assertTrue(player.is_footprint_walkable(player.rect.center, obstacles, polygon))

        assert_walkable()
        for _ in range(4):
            self.change_surface(640, 480)
            assert_walkable()
            self.change_surface(800, 600)
            assert_walkable()
            self.assertEqual(player.rect.center, (44, 306))

    def test_resize_in_exploration_dialogue_and_password_and_without_map(self):
        self.game.game_state = DIALOGUE
        original = self.player.rect.copy()
        self.change_surface(1600, 1200)
        self.assertEqual(self.player.rect.center, (original.centerx * 2, original.centery * 2))
        self.game.game_state = PASSWORD
        self.change_surface(800, 600)
        self.assertEqual(self.player.rect, original)
        self.game.current_space = None
        self.game.game_state = CHOICE
        self.change_surface(1600, 1200)
        self.assertEqual(self.player.rect, original)

    def test_sessionless_full_screen_save_uses_base_dimensions(self):
        self.player.set_geometry_size((60, 72))
        self.player.rect.center = (400, 300)
        self.player.position.update(self.player.rect.topleft)
        self.state["restore_loaded_session"]({"has_player_position": True})
        viewport = self.game_ui.get_space_viewport_rect(self.state["screen"])
        self.assertEqual(self.player.rect.centerx, viewport.width // 2)
        self.assertAlmostEqual(self.player.rect.centery, viewport.height / 2, delta=0.5)
        self.assertEqual(self.player.rect.size, (39, 47))
