import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DeveloperController
from managers import save_manager
from managers.game_manager import GameManager
from mechanisms.chapter4.day_cycle import DayCycle
from mechanisms.chapter4.echo_branch import EchoBranch
from mechanisms.chapter4.lab_investigation import LabInvestigation
from mechanisms.chapter4.time_link import TimeLink
from mechanisms.chapter4.timing_calibration import TimingCalibration
from mechanisms.chapter4.zero_investigation import ZeroInvestigation
from test import test_chapter2_flow as flow
from ui.terminal_readings import remember_terminal_line, terminal_readings

pygame = flow.pygame
SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))


class TerminalPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.game, self.ui = self.f.game, self.f.game_ui

    def read(self, scene, index):
        remember_terminal_line(self.game, scene, index, self.f.dialogues[scene][index])

    def test_intro_reveal_requires_leaving_the_line_and_skip_grants_nothing(self):
        self.game.enter_space("A")
        dialogue = self.f.dialogue
        dialogue.start("intro", self.f.dialogues["intro"])
        dialogue.current_index = 3
        dialogue.page_limit = lambda line, scene, start: len(line["text"]) if start else 3
        self.assertEqual(terminal_readings(self.game)["S02"], "未知")
        for _ in range(3):
            self.f.advance()
            self.assertEqual(terminal_readings(self.game)["S02"], "未知")
        self.f.advance()
        self.assertEqual(terminal_readings(self.game)["S02"], "∞")
        self.assertEqual(terminal_readings(self.game)["S03"], "失敗")
        self.game.reset_game()
        dialogue.start("intro", self.f.dialogues["intro"])
        skip = flow.home_function("skip_current_dialogue", {
            "dialogue_controller": dialogue, "finish_dialogue_and_open_ready_puzzle": Mock(),
        })
        skip()
        self.game.enter_space("A")
        self.assertNotIn("S09", terminal_readings(self.game))

    def test_chapter2_relative_years_and_ambiguous_time(self):
        for room, expected in (("T0", "T+0"), ("T7", "T+7"), ("T3", "T-3")):
            self.game.enter_space(room)
            self.assertEqual(terminal_readings(self.game)["T03"], expected)
        self.game.enter_space("CH2_CORRIDOR")
        self.assertNotIn("T03", terminal_readings(self.game))
        self.read("scene_11_rubbing", 2)
        self.assertEqual(terminal_readings(self.game)["T01"], "--:--")
        self.assertEqual(terminal_readings(self.game)["T02"], "--:--")
        self.assertEqual(terminal_readings(self.game)["S04"], "未知")
        self.read("scene_13_success", 2)
        self.assertEqual(terminal_readings(self.game)["S04"], "不存在")

    def test_mechanisms_and_scope_boundaries(self):
        game = self.game
        game.enter_space("D1")
        game.collapse.start(13.2)
        self.assertEqual(terminal_readings(game)["M04"], "14 秒")
        self.assertNotIn("M05", terminal_readings(game))
        game.inspect_object("d_sink")
        game.chapter3_mechanisms.tap_open = True
        self.assertIn("已供電", terminal_readings(game)["M05"])
        self.assertEqual(game.collapse.remaining, 13.2)

        game.enter_space("C4_WARD")
        game.day_cycle = DayCycle(loop=2, verified=True)
        self.assertEqual(terminal_readings(game)["T05"], "未知")
        game.complete_event("chapter4_b_mark_verified")
        self.assertEqual(terminal_readings(game)["T05"], "時間迴圈已確認")

        game.enter_space("C4_LAB")
        game.lab_investigation = LabInvestigation()
        self.assertEqual(terminal_readings(game)["T01"], "03:47")
        self.assertNotIn("M09", terminal_readings(game))
        game.time_link = TimeLink()
        game.timing_calibration = TimingCalibration()
        self.assertEqual(terminal_readings(game)["M09"], "已合併")
        self.assertEqual(terminal_readings(game)["M11"], "未確認")
        game.timing_calibration.confirmation_dialogue_done = True
        game.timing_calibration.transferred = True
        self.read("scene_22_c_transfer", 0)
        self.assertEqual(terminal_readings(game)["M12"], "已完成")

        game.enter_space("E2_HALL")
        game.echo_branch = EchoBranch()
        self.read("echo_enter", 2)
        echo = terminal_readings(game)
        self.assertEqual((echo["T01"], echo["T04"], echo["M13"]), ("--:--", "03:46", "未確認"))
        self.assertNotIn("M04", echo)
        self.assertNotIn("M12", echo)
        self.assertNotIn("0346", repr(echo))
        game.complete_event("echo_anchor_unlocked")
        self.assertEqual(terminal_readings(game)["M13"], "已確認")
        game.enter_space("C4_LAB")
        lab = terminal_readings(game)
        self.assertEqual(lab["T01"], "03:47")
        self.assertNotIn("T04", lab)
        self.assertIn("樣本", lab["S09"])

        game.enter_space("C4_ZERO")
        game.zero_investigation = ZeroInvestigation()
        self.assertEqual(terminal_readings(game)["T01"], "--:--")
        self.read("scene_24_d", 1)
        self.assertNotIn("S09", terminal_readings(game))
        game.zero_investigation.inspect("d_clock")
        self.assertEqual(terminal_readings(game)["T01"], "03:47")
        self.assertFalse(set(terminal_readings(game)) - set(self.ui.terminal_panel.config["fields"]))

    def test_save_and_reload_earlier_slot_and_gm_reset(self):
        path = Path(gettempdir()) / ("terminal-test-" + uuid4().hex)
        path.mkdir()
        self.addCleanup(path.rmdir)
        for slot in (1, 2):
            self.addCleanup((path / f"slot_{slot}.json").unlink, missing_ok=True)
        with patch.object(save_manager, "SAVE_DIR", path):
            self.game.enter_space("A")
            save_manager.save_game(self.game, 1)
            self.read("intro", 3)
            save_manager.save_game(self.game, 2)
            restored = GameManager()
            self.assertTrue(save_manager.load_game(restored, 2))
            self.assertEqual(terminal_readings(restored)["S02"], "∞")
            self.assertTrue(save_manager.load_game(restored, 1))
            self.assertEqual(terminal_readings(restored)["S02"], "未知")
        dev = DeveloperController(self.game, self.f.story, self.f.interaction, enabled=True)
        self.assertTrue(dev.apply_preset("chapter3_d1_free", gm=True))
        self.assertNotIn("terminal:intro_lock_failed", self.game.knowledge)

    def test_geometry_and_scroll_at_supported_sizes(self):
        panel = self.ui.terminal_panel
        self.game.enter_space("CH2_CORRIDOR")
        self.game.inventory[:] = list(self.f.objects)[:15]
        for size in SIZES:
            screen = pygame.Surface(size)
            hud = self.ui.draw_space_hud(screen, self.game)
            rect = panel.target_rect(screen, self.ui.get_sidebar_rect(screen))
            self.assertEqual(rect.top, hud["_terminal_top"])
            self.assertFalse(rect.colliderect(self.ui.get_space_viewport_rect(screen)))
            for count in (0, 15):
                self.game.inventory[:] = list(self.f.objects)[:count]
                data = self.ui.draw_hotbar(screen, self.game, 0, 0, (-1, -1),
                                           top=hud["_sidebar_hotbar_top"], terminal_top=rect.top)
                self.assertNotIn("inspect", data)
                self.assertTrue(all(hit.bottom <= rect.top for hit in
                                    [*data["slots"], *(data[k] for k in ("left", "right") if data[k])]))
            self.assertNotIn("_terminal_top", self.ui.draw_space_hud(screen, self.game, show_terminal=False))
        self.game.enter_space("D1")
        narrow = pygame.Surface(SIZES[0])
        hud = self.ui.draw_space_hud(narrow, self.game)
        data = self.ui.draw_hotbar(narrow, self.game, 0, 0, (-1, -1),
                                   top=hud["_sidebar_hotbar_top"], terminal_top=hud["_terminal_top"])
        self.assertLessEqual(data["right"].bottom, hud["_terminal_top"])
        self.game.enter_space("CH2_CORRIDOR")
        self.read("scene_09_terminal", 2)
        self.game.learn_knowledge("terminal_message:two:" + "測試長訊息" * 60)
        self.game.knowledge.remove("terminal_message:two:" + self.f.dialogues["scene_09_terminal"][2]["text"])
        screen = self.screen
        rect = panel.target_rect(screen, self.ui.get_sidebar_rect(screen))
        with patch.object(self.ui, "load_image", return_value=None):
            panel.draw(screen, rect, self.game, .05)
        area, limit = panel.scroll_regions["message"]
        self.assertGreater(limit, 0)
        self.assertTrue(panel.scroll(area.center, -1))
        self.assertEqual(panel.offsets["message"], 1)
        self.assertFalse(panel.scroll((0, 0), -1))
        self.read("scene_13_success", 2)
        panel.draw(screen, rect, self.game, .05)
        self.assertIn("S09", panel.flashes)
        panel.draw(screen, rect, self.game, 1)
        self.assertFalse(panel.flashes)
