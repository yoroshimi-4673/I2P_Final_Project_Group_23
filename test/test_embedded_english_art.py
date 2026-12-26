"""In-image translations must keep the original hit boxes and puzzle clues."""
import json
import os
from unittest.mock import patch
from pathlib import Path
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

import localization as loc
from ui import english_art as art
from ui.interaction_ui import InteractionUI
from ui.save_ui import SaveUI
from ui.basketball_ui import ROOT as COURT_ROOT
from ui.coordinate_ui import PHOTO_BACK
from ui.game_ui import ENDINGS, GameUI
from ui.english_art import COURT

DIARY = "assets/素材庫/第二章/T+0/日記内容/"


def pixels(image, rect):
    return pygame.image.tobytes(image.subsurface(rect), "RGBA")


class EmbeddedEnglishArt(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        pygame.display.init()
        pygame.display.set_mode((800, 600))
        self.addCleanup(pygame.quit)
        self.addCleanup(loc.set_language, loc.get_language())
        self.ui = GameUI({"base_resolution": {"width": 800, "height": 600}}, {}, {})

    def pair(self, path):
        loc.set_language("zh-TW")
        zh = self.ui.load_image(path)
        self.assertIsNotNone(zh, path)
        before = pixels(zh, zh.get_rect())
        loc.set_language("en")
        en = self.ui.load_image(path)
        self.assertIsNotNone(en, path)
        self.assertEqual(zh.get_size(), en.get_size(), path)
        self.assertNotEqual(before, pixels(en, en.get_rect()), path)
        self.assertIs(en, self.ui.load_image(path))
        loc.set_language("zh-TW")
        self.assertIs(zh, self.ui.load_image(path))
        self.assertEqual(before, pixels(zh, zh.get_rect()), path)
        return zh, en

    def test_official_art_and_missing_file_panels(self):
        objects = json.loads((art.ART.parents[1] / "data/objects.json").read_text("utf8"))
        paths = {"assets/序章/20.jpg": "visitor_pass",
                 "assets/素材庫/第一章/空間C/photo_back.png": "photo_back",
                 **{DIARY + key + ".png": value for key, value in
                    {**art.SPREADS, **art.SCRAPS}.items()}}
        for key in ("t3_calendar", "t0_calendar", "t7_calendar", "t7_letter"):
            paths[objects[key]["reader_asset"]] = "stationery" if key == "t7_letter" else "calendar"
        self.assertEqual(len(set(paths.values())), 10)
        self.assertEqual([line.count("•") for line in art.LETTER.splitlines()[:3]], [3, 0, 7])
        self.assertIn("water the bud,\nthen close", art.CALENDARS["T+0_calendar_ui.png"])
        for path, name in paths.items():
            with self.subTest(path=path):
                zh, en = self.pair(path)
                source = pygame.image.load(art.ART / (name + ".png"))
                if name in ("calendar", "stationery"):
                    self.assertEqual(pixels(en, (0, 0, 150, 150)), pixels(source, (0, 0, 150, 150)))
                    self.assertNotEqual(pixels(en, en.get_rect()), pixels(source, source.get_rect()))
                else:
                    expected = pygame.transform.smoothscale(source, zh.get_size())
                    self.assertEqual(pixels(en, en.get_rect()), pixels(expected, expected.get_rect()))
                with patch.object(art, "_art", side_effect=FileNotFoundError(name)), self.assertLogs():
                    fallback = art.reading_copy(path, zh)
                self.assertNotEqual(pixels(zh, zh.get_rect()), pixels(fallback, zh.get_rect()))

    def test_live_switch_in_readers_and_derived_caches(self):
        def data(name):
            return json.loads((art.ART.parents[1] / "data" / (name + ".json")).read_text("utf8"))
        objects = data("objects")
        ui = GameUI(data("ui_layout"), data("levels"), objects)
        reader = InteractionUI(ui, None, objects, {}, None)
        save = SaveUI(ui)
        screen = pygame.display.get_surface()
        def check(render):
            frames = []
            for lang in ("zh-TW", "en", "zh-TW"):
                loc.set_language(lang)
                screen.fill("black")
                render()
                frames.append(pixels(screen, screen.get_rect()))
            self.assertNotEqual(frames[0], frames[1])
            self.assertEqual(frames[0], frames[2])
        for key in ("t3_calendar", "t0_calendar", "t7_calendar", "t7_letter"):
            with self.subTest(key=key):
                reader.open_readable(key)
                check(lambda: reader.draw_readable(screen, (-1, -1)))
        rect = pygame.Rect(30, 30, 180, 140)
        check(lambda: save._preview(screen, rect, {}, "assets/序章/20.jpg"))
        check(lambda: ui.draw_item_asset(screen, "t0_diary_page_2", rect))
        for load in (ui._get_trimmed_image, ui.load_asset_without_white_background):
            check(lambda: screen.blit(load(DIARY + "2.png"), (0, 0)))

    def test_diary_before_and_after_restoration(self):
        for page, spread in (("1", "1-2"), ("3", "3-4")):
            original, partial = self.pair(DIARY + page + ".png")
            _, complete = self.pair(DIARY + spread + ".png")
            right = (768, 0, 768, 1024)
            self.assertEqual(pixels(original, right), pixels(partial, right))
            self.assertNotEqual(pixels(complete, right), pixels(partial, right))
        for page in ("2", "4", "5", "5-6"):
            _, paper = self.pair(DIARY + page + ".png")
            self.assertLess(paper.get_at((0, 0)).a, 10)
        loc.set_language("en")
        blank = DIARY + "empty_diary.png"
        self.assertIs(self.ui.load_image(blank), self.ui.image_cache[blank])

    def test_photographs_and_ending_frame(self):
        self.pair("assets/序章/20.jpg")
        self.pair("assets/素材庫/第一章/空間C/photo_back.png")
        zh, en = self.pair(PHOTO_BACK)
        clue = (120, 134, 104, 35)
        self.assertEqual(pixels(zh, clue), pixels(en, clue))
        zh, en = self.pair(ENDINGS["bad_end_01"]["art"])
        for top, height in ((0, 100), (124, 18), (308, 22)):
            strip = (0, top, zh.get_width(), height)
            self.assertEqual(pixels(zh, strip), pixels(en, strip))

    def test_court_names_follow_the_zoom_and_keep_jerseys(self):
        for frame, (jordan, chen, _) in enumerate(COURT, 1):
            zh, en = self.pair(COURT_ROOT + f"過場_球場亮燈/{frame:02}.png")
            for x, y in (jordan, chen):
                name = (x - 13, y - 6, 26, 12)
                self.assertNotEqual(pixels(zh, name), pixels(en, name))
        actors = Path(COURT_ROOT) / "球場角色"
        files = list((self.ui.project_root / actors).glob("*.png"))
        self.assertTrue(files)
        for path in files:
            zh, en = self.pair((actors / path.name).as_posix())
            gap = en.subsurface((0, 13, en.get_width(), 4))
            self.assertEqual(pygame.mask.from_surface(gap, 0).count(), 0, path)
            body = (0, 15, zh.get_width(), zh.get_height() - 15)
            self.assertEqual(pixels(zh, body), pixels(en, body))
