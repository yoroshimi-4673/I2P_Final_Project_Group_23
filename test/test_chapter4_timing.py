import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from game_states import SPACE, SUCCESS, TIMING_CALIBRATION
from managers import save_manager
from managers.chapter4_story import (
    CROSSROADS, C_RECEIVED, C_TIME_RETURN, C_TIMING, C_TIMING_CONFIRMED, C_TIMING_INTRO,
    C_TIMING_PENDING, C_TRANSFER, FUTURE_REPLY, LAST_RECORD,
)
from managers.game_manager import GameManager
from managers.interaction_target_manager import InteractionTargetManager
from managers.lab_investigation import LAB_SPACE
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow
from ui.developer_ui import DeveloperUI
from ui.time_link_ui import TimeLinkUI
from ui.timing_calibration_ui import TimingCalibrationUI


pygame = flow.pygame


class Chapter4TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.game, self.story = self.f.game, self.f.story
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)

    def preset(self, suffix):
        self.assertTrue(self.dev.apply_preset(f"chapter4_c_{suffix}", gm=True))

    def test_timing_transfer_and_reply_with_guarded_steps(self):
        self.preset("rubbed")
        chapter = self.story.chapter4
        self.assertFalse(chapter._enter_timing(intro=True))
        self.preset("reply")
        self.assertFalse(chapter._enter_timing(intro=True))
        self.game.chapter4_route = "B"
        self.assertFalse(chapter._enter_timing(intro=True))
        self.game.chapter4_route = "C"
        self.story.finish_dialogue_action()
        self.assertEqual(self.game.current_scene, C_TIMING_INTRO)
        self.story.finish_dialogue_action()
        self.assertEqual(self.game.current_scene, C_TIMING)
        for beat in (6, 1, 4):
            self.assertTrue(chapter.timing_action(("plan_beat", beat)))
        self.assertFalse(chapter.timing_action("transfer"))
        chapter.timing_action("blue")
        for _ in range(8):
            self.assertTrue(chapter.timing_action("step"))
        self.assertEqual(self.game.current_scene, C_TIMING_CONFIRMED)
        self.assertFalse(chapter.timing_action("step"))
        self.assertFalse(chapter.timing_action("transfer"))
        self.assertFalse(self.game.has_item(LAST_RECORD))
        self.story.finish_dialogue_action()
        self.assertTrue(self.game.timing_calibration.can_transfer)
        self.assertEqual(self.game.current_scene, C_TIMING)
        self.assertTrue(chapter.timing_action("transfer"))
        self.assertFalse(chapter.timing_action("transfer"))
        self.assertEqual(self.game.current_scene, C_TRANSFER)
        self.assertTrue(self.game.has_discovered_item(LAST_RECORD))
        self.assertFalse(self.game.has_item(FUTURE_REPLY))
        self.assertFalse(chapter.time_link_action("receive"))
        self.story.finish_dialogue_action()
        self.assertEqual((self.game.current_scene, self.game.time_link.era), (C_TIME_RETURN, "present"))
        self.assertFalse(chapter.time_link_action("future"))
        self.assertTrue(chapter.time_link_action("receive"))
        self.assertFalse(chapter.time_link_action("receive"))
        self.assertTrue(self.game.time_link.received)
        self.assertEqual(self.game.current_scene, C_RECEIVED)
        ending_manager = Mock()
        flow.home_function("finish_dialogue_and_open_ready_puzzle", {
            "game": self.game, "story_manager": self.story, "interaction_controller": self.f.interaction,
            "ending_manager": ending_manager, "gm_trial_mode": False, "SPACE": SPACE,
        })()
        ending_manager.unlock.assert_not_called()
        self.assertEqual((self.game.current_scene, self.game.current_space, self.game.game_state),
                         (CROSSROADS, LAB_SPACE, SPACE))
        for item in (LAST_RECORD, FUTURE_REPLY, "d_palm"):
            self.assertEqual(self.game.inventory.count(item), 1)
            self.assertTrue(self.game.has_discovered_item(item))
        self.assertFalse(self.game.has_event("chapter_4_completed"))
        self.assertEqual(self.game.chapter, 3)

    def test_gm_presets_and_crossroads_hotspots(self):
        ui = self.f.game_ui
        self.dev.select_category("Chapter 4 C")
        self.dev.open()
        keys = [key for key, _ in DEV_PRESETS["Chapter 4 C"]]
        gm = ui.draw_gm_skip_screen(self.screen, (-1, -1), 6)
        f8 = DeveloperUI(ui).draw(self.screen, (-1, -1), self.dev, self.game, False)
        self.assertEqual([key for _, key in gm["stages"]], keys)
        self.assertEqual([key for key in f8 if key.startswith("chapter4_c_")], keys)
        stages = (("timing", C_TIMING), ("test", C_TIMING), ("error", C_TIMING),
                  ("confirmed", C_TIMING_CONFIRMED), ("transfer", C_TRANSFER),
                  ("receive", C_TIME_RETURN), ("crossroads", CROSSROADS))
        for suffix, scene in stages:
            with self.subTest(suffix=suffix):
                self.preset(suffix)
                self.assertEqual(self.game.current_scene, scene)
                self.assertTrue(self.game.chapter3_trial)
                self.assertTrue(self.game.has_item("d_palm"))
                self.assertTrue(self.game.lab_investigation.palm_read)
                self.assertTrue(self.game.time_link.queued)
        maps = MapManager(self.f.layout, ui, self.game)
        vp = ui.get_space_viewport_surface(self.screen)
        data = maps.build_space_runtime_data(LAB_SPACE, vp)
        objects, regions = data["object_rects"], data["interaction_rects"]
        walls, polygon = list(data["collision_rects"].values()), data["walkable_polygon"]
        player = Player(0, 0)
        targets = InteractionTargetManager(self.f.layout, ui, self.game)
        nav = NavigationController(PathfindingManager(ui), player, self.game, targets, self.f.interaction)
        for obj, caption in (("c_terminal", "第九十九個數字・後續開發中"),
                             ("c4_echo_door", "門縫映出白廊，時鐘顯示 03:46。門框上的三角朝著另一個方向。")):
            self.assertTrue(maps.place_player(player, LAB_SPACE, vp))
            nav.navigate_to_click(objects[obj].center, vp, walls, polygon, objects, regions)
            for _ in range(600):
                if nav.pending_interaction is None:
                    break
                nav.update_player(1 / 60, set(), walls, polygon, vp, objects, regions)
            if obj == "c_terminal":
                buttons = self.f.ui.draw(self.screen, (-1, -1))
                self.f.interaction.handle_click(buttons, buttons["continue"].center)
                self.assertEqual(self.f.ui.result["description"], caption)
            else:
                self.assertEqual(self.f.ui.result["caption"], caption)
            self.f.ui.close()
            self.assertEqual(self.game.current_scene, CROSSROADS)
        self.assertFalse(self.f.interaction.open_object("c_palm"))

    def test_ui_buttons_and_overlay_pause(self):
        ui = self.f.game_ui
        timing_ui, link_ui = TimingCalibrationUI(ui), TimeLinkUI(ui)
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            screen = pygame.Surface(size)
            self.preset("timing")
            for stage in ("timing", "test", "error", "confirmed"):
                self.preset(stage)
                if stage == "confirmed":
                    self.story.finish_dialogue_action()
                timing = self.game.timing_calibration
                before = timing.to_dict()
                buttons = timing_ui.draw(screen, (-1, -1), timing)
                self.assertEqual(timing.to_dict(), before)
                self.assertTrue(all(screen.get_rect().contains(rect) for rect in buttons.values()))
                self.assertTrue(all(not rect.colliderect(ui.get_settings_button_rect(screen)) for rect in buttons.values()))
                if stage == "timing":
                    self.assertEqual(sum(("plan_beat", beat) in buttons for beat in range(1, 9)), 8)
                if stage == "confirmed":
                    self.assertIn("transfer", buttons)
            self.preset("receive")
            self.assertEqual(set(link_ui.draw(screen, (-1, -1), self.game, receiving=True)), {"receive"})

        self.preset("test")
        env = {"game": self.game, "story_manager": self.story, "ui_screen": "game", "UI_GAME": "game",
               "ui_overlay": None, "TIMING_CALIBRATION": TIMING_CALIBRATION}
        click = flow.home_function("handle_timing_click", env)
        update = flow.home_function("update_timing_frame", env)
        buttons = timing_ui.draw(self.screen, (-1, -1), self.game.timing_calibration)
        play = buttons[("play", "test")].center
        self.assertTrue(click(buttons, play))
        update(.6)
        for overlay in ("settings", "save", "developer"):
            env["ui_overlay"] = overlay
            update(4)
            self.assertFalse(click(buttons, play))
            self.assertFalse(self.game.timing_calibration.playing)
            self.assertEqual(self.game.timing_calibration.cursor, 1)
        env["ui_overlay"] = None
        update(2)
        self.assertEqual(self.game.timing_calibration.cursor, 1)
        self.assertTrue(click(buttons, play))
        update(.6)
        self.assertEqual(self.game.timing_calibration.cursor, 2)

    def test_all_checkpoint_saves_and_legacy_pending(self):
        temp = Path(gettempdir()) / f"i2p-timing-{uuid4().hex}"
        temp.mkdir()
        self.addCleanup(temp.rmdir)
        self.addCleanup((temp / "slot_1.json").unlink, missing_ok=True)
        player = Player(123, 234)
        saves = SaveController(game=self.game, player=player, hotbar_controller=None,
                               dialogue_controller=self.f.dialogue, story_manager=self.story)
        with patch.object(save_manager, "SAVE_DIR", temp):
            for stage in ("intro", "timing", "test", "partial", "playing", "paused", "error", "confirmed",
                          "waiting", "transfer", "receive", "received", "crossroads", "legacy"):
                with self.subTest(stage=stage):
                    presets = {"intro": "reply", "partial": "timing", "playing": "test", "paused": "test",
                               "waiting": "confirmed", "received": "receive", "legacy": "reply"}
                    self.preset(presets.get(stage, stage))
                    chapter = self.story.chapter4
                    if stage in ("intro", "waiting"):
                        self.story.finish_dialogue_action()
                    elif stage == "partial":
                        chapter.timing_action(("plan_beat", 6))
                    elif stage in ("playing", "paused"):
                        if stage == "playing":
                            chapter.timing_action("violet")
                            chapter.timing_action(("plan_beat", 8))
                            chapter.timing_action("blue")
                        chapter.timing_action(("play", "plan" if stage == "playing" else "test"))
                        chapter.update_timing(2.4)
                        if stage == "paused":
                            chapter.timing_action("pause")
                    elif stage == "received":
                        chapter.time_link_action("receive")
                    elif stage == "legacy":
                        self.game.current_scene, self.game.game_state = C_TIMING_PENDING, SUCCESS
                    scene, timing, link = self.game.current_scene, self.game.timing_calibration, self.game.time_link
                    position = player.rect.center
                    player.direction = 3
                    expected_index = 0
                    if scene in (C_TIMING_INTRO, C_TIMING_CONFIRMED, C_TRANSFER, C_RECEIVED):
                        expected_index = self.f.dialogue.current_index = 1
                    saves._save(1, (800, 600), None, screenshot=None)
                    session = {}
                    self.assertTrue(save_manager.load_game(self.game, 1, player=player, restored_session=session))
                    self.assertTrue(chapter.restore(session.get("dialogue")))
                    self.assertEqual(self.game.current_scene, C_TIMING if stage == "legacy" else scene)
                    self.assertEqual(self.game.time_link, link)
                    if scene == CROSSROADS:
                        self.assertEqual((self.game.current_space, player.rect.center, player.direction),
                                         (LAB_SPACE, position, 3))
                    self.assertFalse(self.game.timing_calibration.playing)
                    self.assertEqual(self.f.dialogue.current_index, expected_index)
                    if timing is not None:
                        self.assertEqual(self.game.timing_calibration.to_dict(), timing.to_dict())
                    for item in (LAST_RECORD, FUTURE_REPLY):
                        self.assertLessEqual(self.game.inventory.count(item), 1)
                        self.assertLessEqual(self.game.discovered_items.count(item), 1)
