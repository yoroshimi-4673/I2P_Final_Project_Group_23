import ast
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from controllers.hotbar_controller import HotbarController
from game_states import DIALOGUE, PARKOUR, PASSWORD, SPACE, SUCCESS
from test import test_chapter2_flow as flow
from ui.codex_ui import CodexUI
from ui.terminal_readings import terminal_readings


pygame = flow.pygame


class HudFrameIntegrationTests(unittest.TestCase):
    # 採用整合美術前實際量得的座標
    VIEWPORTS = {
        (640, 480): (10, 143, 380, 285),
        (800, 600): (12, 153, 524, 393),
        (1024, 768): (15, 194, 672, 504),
        (1200, 900): (19, 229, 784, 588),
    }

    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.fixture = flow.Chapter2FlowTests()
        self.fixture.screen = self.screen
        self.fixture.setUp()
        self.game = self.fixture.game
        self.ui = self.fixture.game_ui

    def test_source_alpha_and_registered_frames(self):
        frames = self.fixture.layout["shared_ui_assets"]["frames"]
        expected = {
            "chapter_header": ("01_章節標題長框.png", (1280, 74)),
            "game_viewport": ("02_遊戲畫面框.png", (864, 656)),
            "right_sidebar": ("03_右側資訊欄框.png", (392, 788)),
        }
        for name, (filename, size) in expected.items():
            with self.subTest(name=name):
                self.assertEqual(frames[name], f"assets/素材庫/UI/UI框/{filename}")
                source = self.ui.load_image(frames[name])
                self.assertEqual(source.get_size(), size)
                self.assertTrue(source.get_masks()[3])
                left, top, right, bottom = self.fixture.layout["space_hud_frames"][name]["source"]
                opening = pygame.Rect(left, top, size[0] - left - right, size[1] - top - bottom)
                self.assertFalse(source.subsurface(opening).get_bounding_rect())
        self.assertTrue(frames["console"].endswith("/控制台框.png"))
        handle = self.fixture.objects["d_handle"]["ui_asset"]
        self.assertEqual(handle, "assets/素材庫/第三章/物件/金屬水龍頭把手.png")
        self.assertEqual(self.ui.load_image(handle).get_size(), (362, 362))

        def unique_object_keys(pairs):
            keys = [key for key, _ in pairs]
            self.assertEqual(len(keys), len(set(keys)))
            return dict(pairs)

        json.loads((flow.ROOT / "data" / "objects.json").read_text(encoding="utf-8"),
                   object_pairs_hook=unique_object_keys)

    def test_frames_render_without_touching_viewport_or_hud_hitboxes(self):
        for (size, expected), room in zip(self.VIEWPORTS.items(), ("A", "T0", "D2", "C4_LAB")):
            with self.subTest(size=size, room=room):
                self.game.enter_space(room)
                self.game.demo_mode = room == "T0"
                display = pygame.Surface(size)
                viewport = self.ui.get_space_viewport_rect(display)
                self.assertEqual(tuple(viewport), expected)
                self.assertIsNone(self.ui.screen_to_viewport((viewport.x - 1, viewport.centery), display))
                for local in ((0, 0), (viewport.width - 1, viewport.height - 1), (182, 55)):
                    point = self.ui.viewport_to_screen(local, display)
                    self.assertEqual(point, (expected[0] + local[0], expected[1] + local[1]))
                    self.assertEqual(self.ui.screen_to_viewport(point, display), local)

                # 比較整個探索畫布及各外框像素
                display.fill((8, 13, 16))
                self.ui.draw_space(display.subsurface(viewport), self.game, (-1, -1))
                pixels = pygame.image.tobytes(display.subsurface(viewport), "RGB")
                with (
                    patch.object(self.ui, "draw_tutorial_hint"),
                    patch.object(self.ui.space_hud_frames, "draw_nine_slice",
                                 wraps=self.ui.space_hud_frames.draw_nine_slice) as render,
                ):
                    buttons = self.ui.draw_space_hud(display, self.game)
                self.assertEqual(pygame.image.tobytes(display.subsurface(viewport), "RGB"), pixels)
                self.assertEqual(render.call_count, 3)
                header, border, sidebar = [call.args[2] for call in render.call_args_list]
                self.assertTrue(header.contains(buttons["codex"]))
                self.assertEqual(border, viewport.inflate(16, 16))
                self.assertFalse(border.colliderect(sidebar))
                self.assertFalse(border.colliderect(header))
                self.assertEqual(sidebar, self.ui.get_sidebar_rect(display))
                self.assertTrue(all(display.get_rect().contains(rect) for rect in (header, border, sidebar)))
                for call in render.call_args_list:
                    source, rect, source_insets, display_insets = call.args[1:]
                    key = source, rect.size, tuple(source_insets), tuple(display_insets)
                    rendered = self.ui.space_hud_frames.cache[key]
                    self.assertTrue(rendered.get_bounding_rect())
                    self.assertEqual(rendered.get_at(rendered.get_rect().center).a, 0)
                self.assertEqual(self.ui.terminal_panel.values, terminal_readings(self.game))
                console = self.fixture.layout["shared_ui_assets"]["frames"]["console"]
                self.assertIn(self.ui.load_image(console), [key[0] for key in self.ui.terminal_panel.frames.cache])
                if size == (800, 600):
                    # 固定人工驗收後的按鈕命中範圍
                    self.assertEqual(
                        {key: tuple(buttons[key]) for key in ("sound", "settings", "toggle_markers", "codex")},
                        {"sound": (536, 7, 134, 38), "settings": (678, 7, 106, 38),
                         "toggle_markers": (516, 59, 134, 34), "codex": (660, 59, 116, 34)},
                    )

    def test_existing_render_gate_controls_all_three_frames(self):
        home = flow.ROOT / "game_home.py"
        tree = ast.parse(home.read_text(encoding="utf-8"))
        # 執行正式渲染條件以避開遊戲迴圈
        game_branch = next(node for node in ast.walk(tree) if isinstance(node, ast.If)
                           and ast.unparse(node.test) == "ui_screen == UI_GAME"
                           and any(isinstance(child, ast.If) and ast.unparse(child.test) == "game.game_state == DIALOGUE"
                                   for child in node.body))
        hud_branch = next(node for node in game_branch.body if isinstance(node, ast.If)
                          and isinstance(node.body[0], ast.Assign)
                          and isinstance(node.body[0].value, ast.Call)
                          and getattr(node.body[0].value.func, "attr", None) == "draw_space_hud")
        gate = ast.If(test=game_branch.test,
                      body=[ast.If(test=hud_branch.test, body=[hud_branch.body[0]], orelse=[])], orelse=[])
        render = compile(ast.fix_missing_locations(ast.Module(body=[gate], type_ignores=[])), str(home), "exec")
        background = flow.home_function("draw_dialogue_background", {
            "pygame": pygame, "game": self.game, "game_ui": self.ui,
            "dialogue_controller": self.fixture.dialogue, "draw_t7_power_outage_overlay": Mock(),
        })
        self.game.enter_space("CH2_CORRIDOR")
        for label, ui_screen, state, scene_id, overlay, demo, visible in (
            ("正式探索", "game", SPACE, None, None, False, True),
            ("Demo 探索", "game", SPACE, None, None, True, True),
            ("一般調查", "game", PASSWORD, None, None, False, True),
            ("探索對話", "game", DIALOGUE, "scene_09_terminal", None, False, True),
            ("純劇情", "game", DIALOGUE, "scene_14", None, False, False),
            ("跑酷", "game", PARKOUR, None, None, False, False),
            ("主選單", "menu", SPACE, None, None, False, False),
            ("設定背景", "game", SPACE, None, "settings", False, True),
            ("存檔背景", "game", SPACE, None, "save", False, True),
            ("圖鑑", "codex", SPACE, None, None, False, False),
            ("Demo 結尾", "game", SUCCESS, "demo_end", None, True, False),
            ("正式版章節結尾", "game", SUCCESS, "chapter_2_end", None, False, False),
        ):
            with self.subTest(label=label):
                self.game.game_state = state
                self.game.current_scene = scene_id
                self.game.demo_mode = demo
                self.fixture.dialogue.dialogue_id = scene_id
                dialogue_has_hud = state == DIALOGUE and background(self.screen, (-1, -1), draw_player=False)
                namespace = {
                    "ui_screen": ui_screen, "UI_GAME": "game", "ui_overlay": overlay,
                    "SPACE": SPACE, "PASSWORD": PASSWORD, "game": self.game,
                    "dialogue_has_hud": dialogue_has_hud, "game_ui": self.ui, "screen": self.screen,
                    "story_manager": self.fixture.story,
                    "mouse_pos": (-1, -1), "settings_controller": SimpleNamespace(volume=50),
                    "show_interaction_markers": True, "dt": 0,
                }
                with patch.object(self.ui.space_hud_frames, "draw_nine_slice",
                                  wraps=self.ui.space_hud_frames.draw_nine_slice) as frames:
                    exec(render, namespace)
                    self.assertEqual(frames.call_count, 3 if visible else 0)

    def test_handle_art_at_acquisition_hotbar_inspection_and_codex(self):
        f = self.fixture
        f.story.start_scene_16()
        f.finish()
        codex = CodexUI(self.ui, flow.load_data("codex"), f.objects)
        codex.select_item("d_handle")
        hotbar = HotbarController(self.game, self.ui, f.ui, f.interaction)

        def click_object(object_id, action):
            f.interaction.open_object(object_id)
            buttons = f.ui.draw(self.screen, (-1, -1))
            f.interaction.handle_click(buttons, buttons[action].center)

        def assert_handle_drawn(surface, item, rect, *args, **kwargs):
            if item != "d_handle":
                return draw_item(surface, item, rect, *args, **kwargs)
            before = pygame.image.tobytes(surface.subsurface(rect), "RGB")
            self.assertTrue(draw_item(surface, item, rect, *args, **kwargs))
            self.assertNotEqual(pygame.image.tobytes(surface.subsurface(rect), "RGB"), before)
            return True

        self.assertFalse(codex.is_unlocked(self.game, "d_handle"))
        with patch.object(self.ui, "draw_item_asset", wraps=self.ui.draw_item_asset) as art:
            codex.draw_item_modal(self.screen, self.game, (-1, -1))
            art.assert_not_called()

        click_object("d1_bed", "enter")
        click_object("d_valve", "operate")
        click_object("d3_valve_rift", "enter")
        click_object("d_tank", "operate")
        self.assertEqual(self.game.inventory.count("d_handle"), 1)
        self.assertEqual(f.ui.mode, "item_notification")
        self.assertEqual(f.ui.notification["item_id"], "d_handle")

        # 四種介面都須真正繪製把手像素
        draw_item = self.ui.draw_item_asset
        with patch.object(self.ui, "draw_item_asset", side_effect=assert_handle_drawn) as art:
            buttons = f.ui.draw(self.screen, (-1, -1))
            art.assert_called_once()
            f.interaction.handle_click(buttons, buttons["ok"].center)
            self.assertFalse(f.ui.is_open())
            art.reset_mock()
            self.ui.draw_hotbar(self.screen, self.game, 0, 0, (-1, -1))
            self.assertIn("d_handle", [call.args[1] for call in art.call_args_list])
            art.reset_mock()
            hotbar.open_item("d_handle")
            self.assertEqual(f.ui.mode, "item")
            detail = f.ui.draw(self.screen, (-1, -1))
            art.assert_called_once()
            f.interaction.handle_click(detail, detail["close"].center)
            self.assertFalse(f.ui.is_open())

        click_object("d2_cabinet", "enter")
        click_object("d_sink", "operate")
        self.assertFalse(self.game.has_item("d_handle"))
        self.assertTrue(codex.is_unlocked(self.game, "d_handle"))
        with patch.object(self.ui, "draw_item_asset", side_effect=assert_handle_drawn) as art:
            codex.draw_item_modal(self.screen, self.game, (-1, -1))
            art.assert_called_once()

        click_object("d1_cabinet", "enter")
        f.interaction.open_object("d_tank")
        self.assertNotIn("operate", f.ui.draw(self.screen, (-1, -1)))

        # 繼續點擊機關直到進入白門劇情
        click_object("d2_cabinet", "enter")
        click_object("d_sink", "operate")
        self.assertTrue(self.game.chapter3_mechanisms.tap_open)
        self.assertFalse(self.game.chapter3_mechanisms.powered)
        click_object("d1_bed", "enter")
        click_object("d_valve", "operate")
        self.assertTrue(self.game.chapter3_mechanisms.powered)
        click_object("d_white_door", "operate")
        self.assertTrue(self.game.has_event("d_white_door_opened"))
        self.assertEqual(f.dialogue.dialogue_id, "scene_17")
