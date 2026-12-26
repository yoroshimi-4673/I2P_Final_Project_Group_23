import unittest
from unittest.mock import Mock, patch

from test import test_chapter2_flow as flow
from ui.button_renderer import ButtonRenderer
from ui.choice_renderer import option_label
from ui.dialogue_ui import ChoiceController, draw_choice_panel

pygame = flow.pygame
SCENES = ("scene_04_choice", "scene_18_choice", "scene_19_choice")
SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))


class ChoiceUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = f = flow.Chapter2FlowTests()
        f.screen = self.screen
        f.setUp()
        self.ui = f.game_ui
        self.controller = ChoiceController()
        namespace = {"pygame": pygame, "choice_controller": self.controller, "story_manager": Mock()}
        self.story = namespace["story_manager"]
        self.key = flow.home_function("handle_choice_key", namespace)
        self.click = flow.home_function("handle_choice_click", namespace)

    def draw(self, scene, screen, point=(-1, -1), **kwargs):
        if scene == SCENES[0]:
            return draw_choice_panel(screen, self.controller, self.ui.font_large,
                                     self.ui.font_ui, point, dialogue_box=self.ui.story_dialogue_box, **kwargs)
        return self.ui.draw_chapter3_choices(screen, point, self.controller, **kwargs)

    def test_formal_options_use_shared_frames_and_portrait_at_four_sizes(self):
        box = self.ui.story_dialogue_box
        for scene in SCENES:
            choice = self.f.dialogues[scene]
            self.controller.start(scene, choice)
            for size in SIZES:
                with self.subTest(scene=scene, size=size):
                    screen = pygame.Surface(size)
                    with patch.object(box, "draw_frame", wraps=box.draw_frame) as frame, \
                            patch.object(box, "resolve_portrait", wraps=box.resolve_portrait) as portrait, \
                            patch.object(self.ui, "load_image", wraps=self.ui.load_image) as load:
                        buttons = self.draw(scene, screen)
                    keys = [call.args[1] for call in frame.call_args_list]
                    self.assertEqual(keys.count("button"), 3)
                    self.assertIn("dialogue", keys)
                    if scene == SCENES[0]:
                        portrait.assert_not_called()
                    else:
                        portrait.assert_called_once_with("黎念", scene)
                        self.assertIn("save_slot", keys)
                    legacy = {option["asset"] for _, option in buttons if option["asset"]}
                    self.assertFalse(legacy & {call.args[0] for call in load.call_args_list})
                    self.assertEqual([opt["text"] for _, opt in buttons],
                                     [entry["text"] for entry in choice["options"].values()])
                    self.assertEqual(len({rect.y for rect, _ in buttons}), 1)
                    self.assertTrue(all(screen.get_rect().contains(rect) for rect, _ in buttons))

    def test_narrow_layout_wraps_and_focus_area_matches_clicks(self):
        scene = SCENES[2]
        self.controller.start(scene, {
            "prompt": "在病房裡選擇下一步。",
            "options": {"A": {"text": "A、這一段特別長的選項必須完整顯示，不縮小文字。"},
                        "B": {"text": "讓他說", "enabled": False},
                        "C": {"text": "抱住她，不說"}},
        })
        self.assertEqual(option_label(self.controller.options[0]), "這一段特別長的選項必須完整顯示，不縮小文字。")
        area = pygame.Rect(18, 100, 240, 475)
        buttons = self.draw(scene, self.screen, area=area)
        self.assertEqual([option["id"] for _, option in buttons], list("AC"))
        self.assertEqual(buttons[0][0].x, buttons[1][0].x)
        self.assertGreater(buttons[0][0].height, buttons[1][0].height)
        self.assertTrue(all(area.contains(rect) for rect, _ in buttons))
        self.click(buttons, buttons[1][0].center, overlay="settings")
        self.story.start_choice_result.assert_not_called()
        self.click(buttons, buttons[1][0].center)
        self.click(buttons, buttons[0][0].center)
        self.story.start_choice_result.assert_called_once_with(buttons[1][1])
        self.assertEqual(self.draw(scene, self.screen, area=area), [])

    def test_keyboard_navigation_shortcuts_and_exactly_one_result(self):
        key = lambda code, **kwargs: pygame.event.Event(pygame.KEYDOWN, key=code, **kwargs)
        for scene in SCENES:
            for code, name in ((pygame.K_a, "A"), (pygame.K_b, "B"), (pygame.K_c, "C")):
                self.story.reset_mock()
                self.controller.start(scene, self.f.dialogues[scene])
                self.key(key(code), overlay="save")
                self.key(key(code, repeat=True))
                self.story.start_choice_result.assert_not_called()
                self.key(key(code))
                self.key(key(code))
                result = self.controller.options["ABC".index(name)]
                self.story.start_choice_result.assert_called_once_with(result)
        self.story.reset_mock()
        self.controller.start(SCENES[0], {"options": {"A": {}, "B": {"enabled": False}, "C": {}}})
        self.key(key(pygame.K_b))
        self.story.start_choice_result.assert_not_called()
        self.key(key(pygame.K_DOWN))
        self.assertEqual(self.controller.selected_index, 2)
        self.key(key(pygame.K_RIGHT))
        self.assertEqual(self.controller.selected_index, 0)
        self.key(key(pygame.K_LEFT))
        self.key(key(pygame.K_RETURN))
        self.assertEqual(self.story.start_choice_result.call_args.args[0]["id"], "C")

    def test_button_states_complete_asset_and_missing_frame(self):
        box = self.ui.story_dialogue_box
        renderer = ButtonRenderer(box)
        rect = pygame.Rect(20, 20, 220, 48)
        outputs = set()
        for state in ("normal", "hovered", "pressed", "keyboard_focus", "selected", "disabled"):
            tile = pygame.Surface((260, 100), pygame.SRCALPHA)
            hit = renderer.draw(tile, rect, "走到床邊", shortcut="A", state=state)
            self.assertEqual(hit, None if state == "disabled" else rect)
            outputs.add(pygame.image.tobytes(tile, "RGBA"))
        self.assertGreaterEqual(len(outputs), 5)
        path = self.f.dialogues[SCENES[1]]["options"]["A"]["asset"]
        original = pygame.image.tobytes(self.ui.load_image(path), "RGBA")
        with patch.object(box, "draw_frame") as draw:
            renderer.draw(self.screen, rect, "不疊字", shortcut="B", asset=path, state="disabled")
        draw.assert_not_called()
        self.assertEqual(pygame.image.tobytes(self.ui.load_image(path), "RGBA"), original)
        with patch.object(self.ui, "load_image", return_value=None):
            self.assertEqual(renderer.draw(self.screen, rect, "備援"), rect)
