import io
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

from managers.game_manager import GameManager
from test.test_chapter2_flow import home_function, load_data, pygame
from ui.game_ui import GameUI


class GameUIAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.layout = load_data("ui_layout")
        self.ui = GameUI(self.layout, load_data("levels"), load_data("objects"))
        self.events = set()
        self.game = SimpleNamespace(
            current_space="T0", inventory=["t7_letter"],
            has_event=self.events.__contains__, complete_event=self.events.add,
        )
        self.screen = pygame.Surface((800, 600))

    def test_all_registered_assets_load_with_alpha(self):
        for group in self.layout["shared_ui_assets"].values():
            for entry in group.values():
                for path in entry.values() if isinstance(entry, dict) else [entry]:
                    with self.subTest(path=path):
                        image = self.ui.load_image(path)
                        self.assertIsNotNone(image)
                        self.assertTrue(image.get_masks()[3])
                        self.assertGreater(image.get_bounding_rect().width, 0)
                        self.assertIs(image, self.ui.load_image(path))

    def test_art_is_fitted_inside_hitbox_and_opacity_leaves_cache_intact(self):
        path = self.layout["shared_ui_assets"]["buttons"]["toggle_markers"]["selected"]
        original = self.ui.load_image(path)
        hitbox = pygame.Rect(11, 7, 124, 30)
        fitted = self.ui.get_fitted_image_rect(original, hitbox)
        self.assertEqual(fitted.center, hitbox.center)
        self.assertLessEqual(abs(fitted.width - fitted.height * original.get_width() / original.get_height()), 1)

        # 以透明畫布比較開關前後的像素
        canvas = pygame.Surface((150, 50), pygame.SRCALPHA)
        ui = self.ui
        self.assertTrue(ui.draw_shared_ui_asset(canvas, "buttons.toggle_markers", hitbox, state="selected"))
        selected = canvas.get_at(hitbox.center)
        bounds = canvas.get_bounding_rect()
        self.assertTrue(fitted.contains(bounds))
        self.assertEqual(canvas.get_at(hitbox.topleft).a, 0)
        canvas.fill((0, 0, 0, 0))
        self.assertTrue(ui.draw_shared_ui_asset(
            canvas, "buttons.toggle_markers", hitbox, fallback_state="selected", opacity=145,
        ))
        self.assertLess(canvas.get_at(hitbox.center).a, selected.a)
        self.assertEqual(original.get_alpha(), 255)

        self.layout["shared_ui_assets"]["buttons"]["toggle_markers"]["normal"] = path
        canvas.fill((0, 0, 0, 0))
        ui.draw_shared_ui_asset(canvas, "buttons.toggle_markers", hitbox, fallback_state="selected", opacity=145)
        self.assertEqual(canvas.get_at(hitbox.center), selected)

    def test_hud_states_and_clicks_use_existing_rectangles(self):
        with patch.object(self.ui, "draw_shared_ui_asset", wraps=self.ui.draw_shared_ui_asset) as art:
            buttons = self.ui.draw_space_hud(self.screen, self.game, sound_enabled=False, show_markers=False)
            art.assert_any_call(self.screen, "buttons.sound", buttons["sound"], state="muted")
            art.assert_any_call(self.screen, "buttons.settings", buttons["settings"])
            art.assert_any_call(self.screen, "buttons.codex", buttons["codex"])
            art.assert_any_call(self.screen, "buttons.toggle_markers", buttons["toggle_markers"],
                                state="normal", fallback_state="selected", opacity=145)
            self.assertEqual(buttons["settings"], self.ui.get_settings_button_rect(self.screen))
        with patch.object(self.ui, "_draw_framed_hud_button", wraps=self.ui._draw_framed_hud_button) as frame:
            self.assertEqual(buttons, self.ui.draw_space_hud(self.screen, self.game))
            frame.assert_called_once_with(self.screen, "音效開啟", buttons["sound"], icon="icons.sound", hovered=False)

        hotbar = self.ui.draw_hotbar(self.screen, self.game, 0, 0, (0, 0))
        self.assertEqual(len(hotbar["slots"]), 5)
        settings = SimpleNamespace(volume=50)
        item_controller = Mock()
        item_controller.get_selected_item.return_value = "t7_letter"
        open_codex = Mock()
        namespace = {
            "space_hud_buttons": buttons, "settings_controller": settings, "game": self.game,
            "show_interaction_markers": True, "open_codex": open_codex,
            "can_navigate_scene": lambda: True, "hotbar_controller": item_controller,
        }
        click = home_function("handle_exploration_click", namespace)
        for rect in (buttons["sound"], buttons["toggle_markers"], buttons["codex"], hotbar["inspect"]):
            click(rect.center, self.screen, [], [], {}, {}, hotbar, False)
        self.assertEqual(settings.volume, 0)
        self.assertFalse(namespace["show_interaction_markers"])
        open_codex.assert_called_once_with(from_settings=False)
        item_controller.open_item.assert_called_once_with("t7_letter")
        self.assertIsNone(self.ui.draw_hotbar(self.screen, self.game, 1, 0, (0, 0))["inspect"])

    def test_scene_labels_and_hud_render_for_both_chapters(self):
        labels = {
            "A": "空間A", "B": "空間B", "C": "空間C", "CH2_CORRIDOR": "白色通道",
            "T0": "T+0 ・ 現在", "T7": "T+7 ・ 未來", "T3": "T-3 ・ 過去",
        }
        for space, label in labels.items():
            with self.subTest(space=space):
                self.game.current_space = space
                self.assertEqual(self.ui.get_space_display_name(space), label)
                self.assertIn("_sidebar_hotbar_top", self.ui.draw_space_hud(self.screen, self.game))

    def test_markers_use_type_and_event_without_changing_visibility(self):
        game = GameManager()
        game.enter_space("CH2_CORRIDOR")
        markers = self.ui._get_interaction_marker_asset
        self.assertEqual(markers(game, "door_t0"), "markers.locked_door")
        game.complete_event("t0_unlocked")
        self.assertEqual(markers(game, "door_t0"), "markers.passage")
        puzzle = next(key for key, obj in self.ui.objects.items() if obj["type"] == "puzzle")
        self.assertEqual(markers(game, puzzle), "markers.mechanism")
        self.assertEqual(markers(game, "ch2_terminal"), "icons.investigate")

        self.layout["spaces"]["CH2_CORRIDOR"]["objects"]["door_t0"]["visible_after_event"] = "visible"
        rect = pygame.Rect(40, 60, 80, 40)
        rects = {"door_t0": rect}
        player = SimpleNamespace(rect=pygame.Rect(300, 300, 10, 10))
        with patch.object(self.ui, "draw_shared_ui_asset", return_value=True) as draw:
            self.ui.draw_interaction_markers(self.screen, game, rects)
            game.complete_event("visible")
            self.ui.draw_interaction_markers(self.screen, game, rects, player, show_all=False)
            draw.assert_not_called()
            player.rect.center = rect.center
            self.ui.draw_interaction_markers(self.screen, game, rects, player, show_all=False)
            draw.assert_called_once_with(self.screen, "markers.passage", pygame.Rect(68, 68, 24, 24))

    def test_missing_or_corrupt_art_uses_programmatic_button(self):
        assets = self.layout["shared_ui_assets"]
        settings_path = assets["buttons"]["settings"]
        assets["buttons"]["codex"] = "missing_hud_asset.png"
        load = pygame.image.load

        def mock_load(path):
            if path == str(self.ui.project_root / settings_path):
                raise pygame.error("invalid PNG")
            return load(path)

        with redirect_stdout(io.StringIO()) as diagnostics:
            with patch.object(pygame.image, "load", side_effect=mock_load):
                with patch.object(self.ui, "_draw_styled_menu_button") as fallback:
                    buttons = self.ui.draw_space_hud(self.screen, self.game)
                    self.assertEqual(
                        [call.args[1:3] for call in fallback.call_args_list],
                        [("設定", buttons["settings"]), ("道具圖鑑", buttons["codex"])],
                    )
        self.assertIn("圖片載入失敗", diagnostics.getvalue())
        self.assertIn("找不到圖片", diagnostics.getvalue())
