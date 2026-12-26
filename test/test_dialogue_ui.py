import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.save_controller import SaveController
from game_states import DIALOGUE
from test import test_chapter2_flow as flow
from ui.dialogue_ui import DialogueController
from ui.frame_renderer import FrameRenderer
from ui.story_dialogue_box import StoryDialogueBox, wrapped_spans


SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))


class DialogueUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        wrapped_spans.cache_clear()
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.box = StoryDialogueBox(self.f.game_ui)

    def test_nine_slice_alpha_corners_small_targets_and_bounded_cache(self):
        renderer = FrameRenderer(limit=2)
        source = pygame.Surface((12, 12), pygame.SRCALPHA)
        source.fill((221, 142, 38, 255), (0, 0, 3, 3))
        source.fill((45, 90, 155, 125), (3, 3, 6, 6))
        target = pygame.Surface((41, 30), pygame.SRCALPHA)
        area = target.get_rect()
        self.assertTrue(renderer.draw_nine_slice(target, source, area, [3]*4, [3]*4))
        self.assertEqual(target.get_at((1, 1)), source.get_at((1, 1)))
        self.assertEqual(target.get_at(area.center), (45, 90, 155, 125))
        self.assertEqual(target.get_at((40, 29)).a, 0)
        frame = next(iter(renderer.cache.values()))
        target.fill((0, 0, 0, 0))
        renderer.draw_nine_slice(target, source, area, [3]*4, [3]*4)
        self.assertIs(next(iter(renderer.cache.values())), frame)
        for size in ((2, 1), (1, 2), (20, 5)):
            self.assertTrue(renderer.draw_nine_slice(target, source, pygame.Rect((0, 0), size), [3]*4, [3]*4))
        self.assertLessEqual(len(renderer.cache), 2)
        self.assertFalse(renderer.draw_nine_slice(target, source, area, [6]*4, [3]*4))
        self.assertFalse(renderer.draw_nine_slice(target, None, area, [3]*4, [3]*4))

    def test_portrait_mapping_and_safe_fallback(self):
        mapping = self.box.config["portraits"]
        for speaker, path in mapping.items():
            with self.subTest(speaker=speaker):
                self.assertIs(self.box.resolve_portrait(speaker, "scene_09_entry"), self.f.game_ui.load_image(path))
        self.assertIs(self.box.resolve_portrait("未知", "intro"), self.box.resolve_portrait("旁白", "intro"))
        self.assertIs(self.box.resolve_portrait("黎琛", "scene_12_carving"), self.box.resolve_portrait("他", "intro"))
        self.assertIsNot(self.box.resolve_portrait("黎念", "scene_11_letter"), self.box.resolve_portrait("黎念", "intro"))
        with patch.object(self.f.game_ui, "load_image", return_value=None):
            layout = self.box.layout({"speaker": "黎念", "text": "你好"}, "intro", (800, 600), None)
            self.assertIsNone(layout[3])
            self.assertGreater(layout[7].width, 680)

    def test_pages_keep_offsets_and_complete_once_after_resize(self):
        text = "第一頁：03:47。Mixed words and T+7。\n保留標點，不能漏掉任何一字。" * 10
        dialogue = DialogueController()
        size = (640, 480)
        dialogue.page_limit = lambda line, scene, start: self.box.page_end(
            line, scene, start, size, self.f.game_ui.get_space_viewport_rect(pygame.Surface(size)))
        dialogue.start("scene_09_entry", [{"speaker": "黎琛", "text": text}])
        dialogue.update(.2)
        self.assertEqual(dialogue.visible_characters, 7)
        self.assertEqual(dialogue.advance(), "line_completed")
        self.assertEqual(dialogue.advance(), "next_page")
        start = dialogue.page_start
        size = (1200, 900)
        self.assertEqual(dialogue.page_start, start)
        self.assertEqual(dialogue.current_index, 0)
        pieces = [text[:start]]
        while not dialogue.finished:
            end = dialogue.current_page_end(dialogue.get_current_line())
            start = dialogue.page_start
            self.assertGreater(end, start)
            dialogue.update(50)
            self.assertEqual(dialogue.visible_characters, end)
            pieces.append(text[start:end])
            self.assertEqual(dialogue.advance(), "dialogue_finished" if end == len(text) else "next_page")
        self.assertEqual("".join(pieces), text)
        self.assertEqual(dialogue.advance(), "finished")

    def test_buttons_overlay_and_special_modes_at_four_sizes(self):
        for size in SIZES:
            screen = pygame.Surface(size)
            viewport = self.f.game_ui.get_space_viewport_rect(screen)
            dialogue = DialogueController()
            dialogue.start("scene_09_entry", [{"speaker": "旁白", "text": "試讀 T+7。"}])
            self.assertEqual(set(self.box.draw(screen, dialogue, viewport)), {"skip"})
            dialogue.complete_current_line()
            controls = self.box.draw(screen, dialogue, viewport)
            self.assertTrue(viewport.contains(controls["continue"]))
            self.assertTrue(viewport.contains(controls["skip"]))
            for flags in ({"hide_dialogue_box": True}, {"dialogue_display": "embedded_frame"},
                          {"dialogue_display": "embedded_text"}, {"blackout": True}):
                scene = "true_end_01" if flags.get("blackout") else "intro"
                dialogue.start(scene, [{"speaker": "黎念", "text": "", **flags}])
                with patch.object(self.box, "draw_frame", wraps=self.box.draw_frame) as draw:
                    controls = self.box.draw(screen, dialogue)
                self.assertTrue(all(call.args[1] == "button" for call in draw.call_args_list))
                self.assertEqual(set(controls), set() if flags.get("blackout") else {"continue", "skip"})

    def test_page_save_payload_preserves_line_index(self):
        dialogue = DialogueController()
        dialogue.start("scene_09_entry", [{"text": "前面已讀，後面還在播放。"}])
        dialogue.page_start, dialogue.visible_characters = 5, 7
        self.f.game.game_state = DIALOGUE
        saves = SaveController(game=self.f.game, dialogue_controller=dialogue, story_manager=self.f.story)
        with patch("controllers.save_controller.save_manager.save_game") as save:
            saves._save(1, (800, 600), None, screenshot=None)
        payload = save.call_args.kwargs["session"]["dialogue"]
        self.assertEqual((payload["index"], payload["visible_characters"], payload["page_start"]), (0, 7, 5))

    def test_scripted_text_fits_at_all_supported_viewport_widths(self):
        for size in SIZES:
            screen = pygame.Surface(size)
            viewport = self.f.game_ui.get_space_viewport_rect(screen)
            for scene, lines in self.f.dialogues.items():
                if not isinstance(lines, list):
                    continue
                for line in lines:
                    text = line.get("text", "")
                    for area in (None, viewport):
                        layout = self.box.layout(line, scene, size, area)
                        if layout[0] in ("hidden", "embedded_text"):
                            continue
                        font, body, spacing = layout[6], layout[7], layout[9]
                        page = 0
                        while page < len(text):
                            rows = self.box.page_rows(line, page, layout)
                            self.assertGreater(rows[-1][1], page)
                            self.assertLessEqual((len(rows) - 1) * spacing + font.get_height(), body.height)
                            for start, end in rows:
                                self.assertLessEqual(font.size(text[start:end].rstrip("\n"))[0], body.width)
                            page = rows[-1][1]

    def test_intro_skip_can_finish_paginated_text(self):
        dialogue = DialogueController()
        dialogue.start("intro", [{"text": "必須顯示兩頁以上"}])
        dialogue.page_limit = lambda line, scene, start: start + 1
        finish = Mock()
        skip = flow.home_function("skip_current_dialogue", {
            "dialogue_controller": dialogue, "finish_dialogue_and_open_ready_puzzle": finish,
        })
        skip()
        self.assertTrue(dialogue.finished)
        finish.assert_called_once_with()
