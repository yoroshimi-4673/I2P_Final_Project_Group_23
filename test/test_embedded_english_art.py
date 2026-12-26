"""In-image translations must keep the original hit boxes and puzzle clues."""
import os
from pathlib import Path
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

import localization as loc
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
