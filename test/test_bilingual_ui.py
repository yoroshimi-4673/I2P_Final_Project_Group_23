"""Display and story state must remain independent at 800 x 600."""
import json
import os
from pathlib import Path
from string import Formatter
from tempfile import gettempdir
from uuid import uuid4
import unittest
from unittest.mock import patch

import pygame

import localization as loc
from controllers.save_controller import SaveController
from controllers.settings_controller import SettingsController
from game_states import DIALOGUE
from test import test_chapter2_flow as flow
from ui.game_ui import ENDINGS
from ui.save_ui import SaveUI
from ui.codex_ui import CodexUI
from ui.sixty_seven_ui import draw_race
from ui.timing_calibration_ui import BOARD, TimingCalibrationUI
from managers.sixty_seven_manager import Race
from mechanisms.chapter4.timing_calibration import TimingCalibration


class TextScreen(pygame.Surface):
    def blit(self, source, dest, *args, **kwargs):
        if source in self.labels:
            rect = source.get_rect(topleft=dest[:2])
            self.case.assertTrue(self.get_rect().contains(rect), (self.labels[source], rect))
        return super().blit(source, dest, *args, **kwargs)


class BilingualUI(unittest.TestCase):
    def setUp(self):
        self.addCleanup(loc.set_language, loc.get_language())
        loc.set_language("en")
        pygame.font.init()
        pygame.display.init()
        pygame.display.set_mode((800, 600))
        self.addCleanup(pygame.quit)
        self.screen = TextScreen((800, 600))
        self.screen.case = self
        self.screen.labels = {}
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.ui = self.f.game_ui

    def test_demo_save_notice_clears_settings_buttons(self):
        class NoticeScreen(pygame.Surface):
            def blit(surface, source, dest, *args, **kwargs):
                rect = super().blit(source, dest, *args, **kwargs)
                if source is notice:
                    positions.append(rect)
                return rect

        for language in ("en", "zh-TW"):
            loc.set_language(language)
            for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
                with self.subTest(language=language, size=size):
                    positions = []
                    screen = NoticeScreen(size)
                    render = self.ui.font_small.render
                    notice = render("試玩模式不支援正式存檔", True, "white")
                    def render_hint(text, *args):
                        return notice if text == "試玩模式不支援正式存檔" else render(text, *args)
                    with patch.object(self.ui.font_small, "render", side_effect=render_hint):
                        buttons = self.ui.draw_settings_overlay(
                            screen, (-1, -1), 50, allow_save=False, trial_mode=True,
                            language=language, autosave_scope="locked")
                    self.assertEqual(len(positions), 1)
                    self.assertGreaterEqual(positions[0].top, buttons["tutorial"].bottom)
                    self.assertLessEqual(positions[0].bottom, buttons["menu"].top)

    def test_gallery_and_gm_back_use_visible_text_button(self):
        for language in ("zh-TW", "en"):
            loc.set_language(language)
            for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
                screen = pygame.Surface(size)
                for draw, args in ((self.ui.draw_ending_codex_screen, (self.f.game,)),
                                   (self.ui.draw_gm_skip_screen, ())):
                    with self.subTest(language=language, size=size, view=draw.__name__):
                        first = draw(screen, *args, (-1, -1))["back"]
                        self.assertTrue(screen.get_rect().contains(first))
                        with patch.object(self.ui, "draw_button", wraps=self.ui.draw_button) as button:
                            hovered = draw(screen, *args, first.center)["back"]
                        button.assert_any_call(screen, "返回", hovered, True)
                        self.assertEqual(first, hovered)
                        self.assertNotIn("assets/素材庫/主選單/icon_back.png", self.ui.image_cache)

    def test_t3_note_keeps_text_above_close_button(self):
        self.f.game.add_item("t3_note")
        view = self.f.ui
        view.open_object("t3_note")
        for language in ("en", "zh-TW"):
            with self.subTest(language=language):
                loc.set_language(language)
                with patch.object(view, "draw_multiline_text", wraps=view.draw_multiline_text) as draw:
                    buttons = view.draw(self.screen, (-1, -1))
                draw.assert_called_once()
                self.assertEqual(draw.call_args.args[1], self.f.objects["t3_note"]["description"])
                bottom = view.draw_multiline_text(*draw.call_args.args, **draw.call_args.kwargs)
                self.assertLessEqual(bottom, buttons["close"].top)
                self.assertTrue(self.screen.get_rect().contains(buttons["close"]))

    def test_templates_and_story_values(self):
        templates = loc.CATALOG_PATH.with_name("en_dynamic.json")
        for key, value in json.loads(templates.read_text(encoding="utf8")).items():
            def fields(t):
                return sorted(n for _, n, _, _ in Formatter().parse(t) if n)
            self.assertEqual(fields(key), fields(value), key)
        for key, expected in (
            ("一月・二月（1 / 3）", "January–February (1 / 3)"),
            ("空間A：81%", "Space A: 81%"),
            ("[E] 互動：回白色通道", "[E] Interact: Return to the White Corridor"),
            ("黎琛   2 : 0   喬丹", "Li Chen   2 : 0   Jordan"),
            ("冷卻 1.2 秒", "Cooldown: 1.2 s"),
            ("剩餘嘗試次數：3", "Attempts remaining: 3"),
            ("目前可進入：T+0、T+7。", "Accessible now: T+0, T+7."),
            ("觀察一次紙頁開合 · 紙頁收起", "Watch the page open and close · Page folded"),
            ("觀察一次紙頁開合 · 紙頁開合中", "Watch the page open and close · Page moving"),
            ("觀察一次紙頁開合 · 紙頁完全平放", "Watch the page open and close · Page flat"),
            ("坍縮 6.7", "Collapse: 6.7"),
        ):
            self.assertEqual(loc.translate(key), expected)
        for unlocked in range(8):
            with patch.object(self.f.game, "is_time_door_unlocked",
                              side_effect=lambda room: unlocked & {"T0": 1, "T7": 2, "T3": 4}[room]):
                self.f.story.inspect_chapter2_terminal()
                for line in self.f.dialogue.display_lines:
                    self.assertNotRegex(line["text"], "[一-鿿]")

    def test_all_dialogue_pages(self):
        box = self.ui.story_dialogue_box
        for scene, script in self.f.dialogues.items():
            if not isinstance(script, list):
                continue
            for area in (None, self.ui.get_space_viewport_rect(self.screen)):
                for source in script:
                    text = loc.translate(source.get("text", ""))
                    self.assertNotRegex(text, "[一-鿿]", scene)
                    line = dict(source, text=text)
                    layout = box.layout(line, scene, self.screen.get_size(), area)
                    if layout[0] in ("hidden", "embedded_text"):
                        continue
                    font, body, spacing = layout[6], layout[7], layout[9]
                    start = 0
                    while start < len(text):
                        rows = box.page_rows(line, start, layout)
                        self.assertGreater(rows[-1][1], start)
                        for i, (a, b) in enumerate(rows):
                            surface = font.render(text[a:b].strip(), True, "white")
                            rect = surface.get_rect(topleft=(body.x, body.y + i*spacing))
                            if rect.width:
                                self.assertTrue(body.contains(rect), (scene, text[a:b], rect, body))
                                self.screen.blit(surface, rect)
                        start = rows[-1][1]

    def test_switch_and_resume_on_second_page(self):
        d = self.f.dialogue
        lines = [{"text": "黎琛"}, {"text": "黎念" + "\n黎念"*12, "cue": "test"}]
        d.page_limit = lambda line, scene, start: min(start + 20, len(line["text"]))
        d.start("intro", lines)
        d.current_index = 1
        d.update(4)
        self.assertEqual(d.advance(), "next_page")
        d.update(.25)
        self.assertTrue(20 < d.visible_characters < 40)
        self.f.game.game_state = DIALOGUE
        saves = SaveController(game=self.f.game, dialogue_controller=d, story_manager=self.f.story)
        with patch("controllers.save_controller.save_manager.save_game") as save:
            saves._save(1, (800, 600), None, screenshot=None)
        payload = save.call_args.kwargs["session"]["dialogue"]
        self.assertEqual(payload["lines"], lines)
        before = d.visible_characters
        d.start("intro", lines)
        d.current_index = payload["index"]
        d.restore_position(payload)
        self.assertEqual((d.page_start, d.visible_characters), (20, before))
        loc.set_language("zh-TW")
        d.refresh_language()
        self.assertEqual(d.get_current_line(), lines[1])
        self.assertEqual(d.current_index, 1)
        self.assertGreater(d.visible_characters, 0)
        self.assertLessEqual(d.visible_characters, d.current_page_end(d.display_line()))

    def test_language_preference_restart(self):
        tmp = Path(gettempdir()) / f"en02-{uuid4().hex}"
        tmp.mkdir()
        self.addCleanup(tmp.rmdir)
        self.addCleanup((tmp / "CountTo100").rmdir)
        self.addCleanup((tmp / "CountTo100" / "audio.json").unlink, missing_ok=True)
        with patch.dict(os.environ, LOCALAPPDATA=str(tmp)):
            settings = SettingsController()
            settings.toggle_language()
            self.assertEqual(SettingsController().language, "en")
            self.assertEqual(loc.translate("黎念"), "Li Nian")

    def test_reading_assets(self):
        paths = [self.f.objects[k]["reader_asset"] for k in
                 ("t0_calendar", "t3_calendar", "t7_calendar", "t7_letter")]
        paths.extend(p["ui_asset"] for p in self.f.objects["t0_fixed_diary"]["pages"])
        paths.append(BOARD)
        for path in paths:
            loc.set_language("zh-TW")
            original = self.ui.load_image(path)
            loc.set_language("en")
            panel = self.ui.load_image(path)
            self.assertIsNot(original, panel, path)
            self.assertIs(panel, self.ui.load_image(path))
            self.assertEqual(original.get_size(), panel.get_size())
            loc.set_language("zh-TW")
            self.assertIs(original, self.ui.load_image(path))

    def test_real_screen_labels(self):
        s, ui, mouse, game = self.screen, self.ui, (-1, -1), self.f.game
        original = loc.LocalizedFont.render

        def record(font, text, *args, **kwargs):
            label = original(font, text, *args, **kwargs)
            self.assertNotRegex(loc.translate(text), "[一-鿿]")
            if label.get_width():
                s.labels[label] = text
            return label

        with patch.object(loc.LocalizedFont, "render", record):
            ui.draw_main_menu(s, mouse)
            ui.draw_tutorial_guide_overlay(s, mouse)
            game.complete_event("palm_evidence")
            self.f.ui.open_story_evidence("palm_evidence")
            self.f.ui.draw_story_evidence(s, mouse)
            ui.draw_settings_overlay(s, mouse, 100, True, False, True, True, "en")
            for chapter in range(1, 10):
                ui.draw_gm_skip_screen(s, mouse, chapter)
            codex = CodexUI(ui, flow.load_data("codex"), self.f.objects)
            for item in self.f.objects:
                game.discover_item(item)
            codex.draw(s, game, mouse)
            panel = self.f.ui
            for draw in (panel.draw_terminal_fragments, panel.draw_terminal_age_fields):
                art = panel.draw_chapter2_terminal_art(s)
                for hit in draw(s, mouse, art).values():
                    self.assertTrue(s.get_rect().contains(hit))
            panel.draw_water_filter(s, mouse)
            race = Race()
            race.phase = "rules"
            panel.result = {"race": race}
            for number in (1, 2, 3):
                race.round_number = number
                draw_race(panel, s, mouse)
            board = TimingCalibrationUI(ui)
            buttons = board.draw(s, mouse, TimingCalibration())
            self.assertEqual(set(buttons), {("send", n) for n in range(1, 9)})
            game.game_over_reason = "space_c_locked"
            flow.home_function("draw_game_over", dict(game=game, game_ui=ui, screen=s, pygame=pygame))(mouse)
            game.unlocked_endings = set(ENDINGS)
            cards = ui.draw_ending_codex_screen(s, game, mouse)
            for ending in ENDINGS:
                self.assertFalse(cards[ending].colliderect(cards["back"]))
                ui.draw_good_end_01(s, mouse, ending)
            for room in ("A", "B", "C", "T0", "T7", "T3", "D1", "D2", "D3"):
                game.current_space = room
                ui.draw_space_hud(s, game)
            for lines in (("自動存檔完成", "存檔 2"), ("自動存檔失敗", "請手動存檔")):
                rect = ui.draw_autosave_notice(s, lines, True)
                self.assertTrue(s.get_rect().contains(rect))
                self.assertFalse(rect.colliderect(ui.get_hud_sound_button_rect(s)))
            saves = SaveController(game=game, dialogue_controller=self.f.dialogue, story_manager=self.f.story)
            saves.slots = {i: dict(status="EMPTY", exists=False) for i in (1, 2, 3)}
            saves.mode, saves.operation = "slots", "load"
            SaveUI(ui).draw(s, mouse, saves)
