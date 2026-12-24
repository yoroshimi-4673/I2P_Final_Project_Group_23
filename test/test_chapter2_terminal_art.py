import json
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from ui.game_ui import GameUI
from ui.interaction_ui import InteractionUI


class Chapter2TerminalArtTests(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        root = Path(__file__).resolve().parents[1]
        objects = json.loads((root / "data/objects.json").read_text(encoding="utf-8"))
        layout = json.loads((root / "data/ui_layout.json").read_text(encoding="utf-8"))
        asset = root / objects["ch2_terminal"]["terminal_ui_asset"]
        self.image = pygame.image.load(str(asset))
        self.screen = pygame.Surface((800, 600))
        font = pygame.font.Font(None, 20)
        game_ui = SimpleNamespace(
            load_image=Mock(return_value=self.image),
            scale_y=lambda screen, value: round(value * screen.get_height() / 600),
            scale_x=lambda screen, value: round(value * screen.get_width() / 800),
            draw_console_frame=Mock(),
            get_fitted_image_rect=lambda image, rect: GameUI.get_fitted_image_rect(None, image, rect),
            ui_layout=layout, font_ui=font, font_large=font, font_small=font,
            draw_button=Mock(), draw_item_asset=Mock(return_value=True),
        )
        game = Mock()
        game.anchor_verification_complete.return_value = False
        game.has_item.return_value = True
        puzzle = SimpleNamespace(anchor_slots={}, anchor_fragment_positions={},
                                 active_field_id="past", multi_input={})
        self.ui = InteractionUI(game_ui, game, objects, {}, puzzle)
        self.ui.draw_multiline_text = Mock()

    def test_art_and_fragment_targets(self):
        bounds = self.ui.draw_chapter2_terminal_art(self.screen)
        self.assertIsNotNone(bounds)
        buttons = self.ui.draw_terminal_fragments(self.screen, (0, 0), bounds)
        self.assertIn("slot:past", buttons)
        self.assertIn("fragment:past_fragment", buttons)
        self.assertIn("close", buttons)
        self.assertLess(buttons["slot:past"].right, buttons["slot:present"].left)

    def test_age_input_targets(self):
        bounds = self.ui.draw_chapter2_terminal_art(self.screen)
        buttons = self.ui.draw_terminal_age_fields(self.screen, (0, 0), bounds)
        self.assertTrue({"field:past", "field:present", "field:future",
                         "clear", "submit", "back", *map(str, range(10))} <= buttons.keys())
        for rect in buttons.values():
            self.assertTrue(bounds.contains(rect))


if __name__ == "__main__":
    unittest.main()
