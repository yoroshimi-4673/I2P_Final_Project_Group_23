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
            has_item=lambda key: key in self.game.inventory,
            has_discovered_item=lambda key: key in self.game.inventory,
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
        # 核對分層按鈕的文字顏色與命中範圍
        with patch.object(self.ui, "_draw_layered_button", wraps=self.ui._draw_layered_button) as draw:
            buttons = self.ui.draw_space_hud(self.screen, self.game, sound_enabled=False, show_markers=False)
            self.assertEqual(
                [(call.args, call.kwargs.get("text_color")) for call in draw.call_args_list],
                [
                    ((self.screen, "音效關閉", buttons["sound"]), (175, 185, 185)),
                    ((self.screen, "設定", buttons["settings"]), None),
                    ((self.screen, "互動標記", buttons["toggle_markers"]), (135, 150, 150)),
                    ((self.screen, "道具圖鑑", buttons["codex"]), None),
                ],
            )
            self.assertEqual(buttons["settings"], self.ui.get_settings_button_rect(self.screen))
            draw.reset_mock()
            self.assertEqual(buttons, self.ui.draw_space_hud(self.screen, self.game))
            self.assertEqual(
                [(call.args, call.kwargs.get("text_color")) for call in draw.call_args_list],
                [
                    ((self.screen, "音效開啟", buttons["sound"]), (175, 238, 205)),
                    ((self.screen, "設定", buttons["settings"]), None),
                    ((self.screen, "互動標記", buttons["toggle_markers"]), (185, 250, 218)),
                    ((self.screen, "道具圖鑑", buttons["codex"]), None),
                ],
            )

        hotbar = self.ui.draw_hotbar(self.screen, self.game, 0, 0, (0, 0))
        self.assertEqual(len(hotbar["slots"]), 5)
        settings = SimpleNamespace(volume=50)
        from controllers.hotbar_controller import HotbarController
        item_controller = HotbarController(self.game, self.ui, Mock(), Mock())
        item_controller.open_item = Mock()
        open_codex = Mock()
        namespace = {
            "space_hud_buttons": buttons, "settings_controller": settings, "game": self.game,
            "show_interaction_markers": True, "open_codex": open_codex,
            "can_navigate_scene": lambda: True, "hotbar_controller": item_controller,
        }
        namespace["navigation_controller"] = Mock()
        namespace["handle_hotbar_click"] = home_function("handle_hotbar_click", namespace)
        click = home_function("handle_exploration_click", namespace)
        for rect in (buttons["sound"], buttons["toggle_markers"], buttons["codex"], hotbar["slots"][0]):
            # 以滑鼠事件座標呼叫探索點擊處理
            event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)
            click(event.pos, self.screen, [], [], {}, {}, hotbar, False)
        self.assertEqual(settings.volume, 0)
        self.assertFalse(namespace["show_interaction_markers"])
        open_codex.assert_called_once_with(from_settings=False)
        item_controller.open_item.assert_called_once_with("t7_letter")
        self.assertNotIn("inspect", hotbar)
        click(hotbar["slots"][1].center, self.screen, [], [], {}, {}, hotbar, False)
        item_controller.open_item.assert_called_once_with("t7_letter")

    def test_time_room_marker_clicks(self):
        from managers.game_manager import GameManager
        self.game = GameManager()
        viewport = self.ui.get_space_viewport_surface(self.screen)
        nav = Mock()
        click = home_function("handle_exploration_click", dict(
            game_ui=self.ui, navigation_controller=nav, space_hud_buttons={},
            can_navigate_scene=lambda: True, handle_hotbar_click=lambda *_: False))
        for room in ("T3", "T0", "T7"):
            self.game.current_space = room
            expected = {"curtain": (327, 174), "pot": (460, 198)}
            if room != "T7":
                expected["windowsill"] = (402, 168)
            for canvas in (self.screen, viewport):
                rects = self.ui.draw_space(canvas, self.game, (-1, -1))
                self.ui.draw_interaction_markers(canvas, self.game, rects)
                for suffix, point in expected.items():
                    key = room.lower() + "_" + suffix
                    center = self.ui.visible_offset_markers[key].center
                    self.assertEqual(center, self.ui.base_to_viewport(point, canvas))
                    if canvas is viewport:
                        click(self.ui.viewport_to_screen(center, self.screen), self.screen,
                              [], [], rects, {}, None, False)
                        self.assertEqual(nav.navigate_to_click.call_args.args[0], rects[key].center)
            self.game.chapter2_time.set_curtain(room, False)
            self.ui.draw_interaction_markers(viewport, self.game, rects)
            self.assertIn(room.lower() + "_pot", self.ui.visible_offset_markers)
            self.game.chapter2_time.set_curtain(room, True)

    def test_scene_labels_and_hud_render_for_both_chapters(self):
        labels = {
            "A": "空間A", "B": "空間B", "C": "空間C", "CH2_CORRIDOR": "白色通道",
            "T0": "T+0 ・ 現在", "T7": "T+7 ・ 未來", "T3": "T-3 ・ 過去",
        }
        from localization import get_language, set_language
        self.addCleanup(set_language, get_language())
        english = {
            "A": "Space A", "B": "Space B", "C": "Space C", "CH2_CORRIDOR": "White Corridor",
            "T0": "T+0 · Present", "T7": "T+7 · Future", "T3": "T-3 · Past",
        }
        for language, names in (("zh-TW", labels), ("en", english)):
            set_language(language)
            for space, label in names.items():
                with self.subTest(language=language, space=space):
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
        frame_path = self.ui.project_root / "assets/素材庫/UI/UI框/按鍵框.png"
        icon_path = self.ui.project_root / "assets/素材庫/UI/UI圖示/設定.png"
        baseline = self.ui.draw_space_hud(self.screen, self.game)
        frame_type = type(frame_path)
        exists = frame_type.exists
        load = pygame.image.load
        font = self.ui.font_small

        for frame_state in ("missing", "corrupt", "intact"):
            with self.subTest(frame=frame_state):
                # 隔離原圖及裁切圖的載入快取
                def asset_exists(path):
                    return path != icon_path and not (frame_state == "missing" and path == frame_path) and exists(path)

                def load_asset(path):
                    if frame_state == "corrupt" and path == str(frame_path):
                        raise pygame.error("invalid PNG")
                    return load(path)

                # 保持文字尺寸並以透明版本比對
                def render(label, antialias, color):
                    image = font.render(label, antialias, color)
                    if label == "設定":
                        return pygame.Surface(image.get_size(), pygame.SRCALPHA)
                    return image

                with (
                    patch.object(self.ui, "image_cache", {}),
                    patch.object(frame_type, "exists", asset_exists),
                    patch.object(pygame.image, "load", side_effect=load_asset),
                    redirect_stdout(io.StringIO()) as diagnostics,
                ):
                    buttons = self.ui.draw_space_hud(self.screen, self.game)
                    blank = pygame.Surface(self.screen.get_size())
                    with patch.object(self.ui, "font_small", Mock(wraps=font, render=render)):
                        self.ui.draw_space_hud(blank, self.game)

                self.assertEqual(buttons, baseline)
                self.assertTrue(any("找不到圖片" in line and str(icon_path) in line
                                    for line in diagnostics.getvalue().splitlines()))
                rect = buttons["settings"]
                self.assertNotEqual(
                    pygame.image.tobytes(self.screen.subsurface(rect), "RGB"),
                    pygame.image.tobytes(blank.subsurface(rect), "RGB"),
                )
                if frame_state != "intact":
                    # 取樣遠離文字和圓角的底色邊框
                    self.assertEqual(self.screen.get_at((rect.x + 5, rect.centery))[:3], (24, 38, 38))
                    self.assertEqual(self.screen.get_at((rect.x, rect.centery))[:3], (75, 105, 102))
                    message = "找不到圖片" if frame_state == "missing" else "圖片載入失敗"
                    self.assertTrue(any(message in line and str(frame_path) in line
                                        for line in diagnostics.getvalue().splitlines()))
