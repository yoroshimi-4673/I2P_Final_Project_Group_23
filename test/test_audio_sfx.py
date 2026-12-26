import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.save_controller import SaveController
from managers.audio_events import AudioEvents
from managers.audio_manager import AudioManager, TRACKS
from mechanisms.chapter3.counting_game import CountingGame
from mechanisms.chapter4.parkour_manager import ParkourManager
from mechanisms.chapter4.timing_calibration import BEAT_DURATION, TimingCalibration
from mechanisms.chapter4.zero_investigation import ZeroInvestigation
from test import test_chapter2_flow as flow, test_egg_integration as eggs


class EffectsTest(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.f = f = flow.Chapter2FlowTests()
        f.screen = pygame.display.set_mode((800, 600))
        f.setUp()
        self.g = f.game
        self.save = SaveController(game=self.g)
        self.events = AudioEvents(self.g, f.dialogue, f.ui, f.puzzle, self.save)
        self.mixer = Mock()
        self.mixer.Channel.side_effect = lambda i: Mock(get_busy=Mock(return_value=False))
        self.audio = AudioManager(self.mixer)
        self.baseline()

    def baseline(self):
        self.events.reset()
        self.observe()

    def observe(self):
        self.events.observe("game", None, (None,))

    def check(self, *cues):
        self.observe()
        self.observe()
        with patch.object(self.audio, "play_sfx", wraps=self.audio.play_sfx) as play:
            self.events.flush(self.audio)
            self.assertEqual([c.args[0] for c in play.call_args_list], ["SFX_" + k for k in cues])
        self.assertFalse(self.audio.failed)

    def test_investigate_back_and_repeat(self):
        self.g.enter_space("A")
        self.baseline()
        for obj, cue in (("mirror", "ch1_mirror_glitch"), ("mirror", "ch1_mirror_glitch"),
                         ("bed", "world_cabinet_open"), ("a_displayer", "ui_select")):
            self.f.open(obj)
            self.check(cue)
            self.f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
            self.check("ui_back")
            self.check()

    def test_puzzle_exit_cancel_by_mouse_and_escape(self):
        escape = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        for mode, button in (("circuit", "continue"), ("diary_drag", "cancel")):
            for keyboard in (True, False):
                with self.subTest(mode=mode, keyboard=keyboard):
                    self.f.ui.mode = mode
                    self.baseline()
                    self.f.interaction.handle_key(escape)
                    self.check("ui_select")
                    if keyboard:
                        self.f.interaction.handle_key(escape)
                    else:
                        self.f.click(button)
                    self.assertEqual(self.f.ui.mode, mode)
                    self.check("ui_back")
                    self.check()

    def test_save_only_after_success(self):
        with patch.object(self.save, "_save") as write:
            self.save.active_save_slot = 1
            self.save.story_manager = self.f.story
            self.save.settings = Mock(autosave_enabled=False)
            self.f.story.start_scene_14()
            self.f.story.finish_chapter2()
            self.assertFalse(self.save.autosave_active_slot((800, 600)))
            write.assert_not_called()
            self.save.settings.autosave_enabled = True
            self.f.story.start_scene_14()
            self.f.story.finish_chapter2()
            self.assertTrue(self.save.autosave_active_slot((800, 600)))
            self.check()
            write.side_effect = OSError()
            self.save.execute_action(("save", 1))
            self.observe()
            self.assertNotIn("ui_save", self.events.pending)
            self.baseline()
            write.side_effect = None
            self.save.execute_action(("save", 1))
            self.check("ui_save")
            self.g.demo_mode = True
            self.save.execute_action(("save", 1))
            self.check()
            self.assertEqual(write.call_count, 3)

    def test_one_confirmation_and_specific_cue_priority(self):
        for specific in (None, "ui_back", "ui_invalid", "ui_save", "ui_item_get", "world_door_open"):
            with self.subTest(cue=specific), patch.object(self.audio, "play_sfx") as play:
                self.events.select()
                self.events.select()
                if specific:
                    self.events.pending.append(specific)
                self.events.flush(self.audio)
                play.assert_called_once_with("SFX_" + (specific or "ui_select"))
                self.assertFalse(self.events.pending)

    def test_dialogue_pages_photo(self):
        f = self.f
        f.story.start_new_game()
        self.baseline()
        f.dialogue.advance(skip_pages=True)
        self.check("ui_dialogue_next")
        f.ui.mode = "diary_reader"
        self.baseline()
        f.puzzle.diary_reader_page += 1
        self.check("ui_book_page")
        f.ui.mode = "photo"
        self.baseline()
        f.ui.photo_side = "back"
        self.check("ui_book_page")
        self.g.zero_investigation = ZeroInvestigation()
        self.g.zero_investigation.inspect("d_photo")
        self.baseline()
        self.g.zero_investigation.flip_photo()
        self.check("ui_book_page")

    def test_zero_lines(self):
        for scene, cues in (("scene_26_d_photo", ["c4_zero_knock"] * 2),
                            ("scene_27_d", ["world_step_a", "world_door_open"])):
            self.g.current_scene = scene
            self.f.dialogue.start(scene, self.f.dialogues[scene])
            while not self.f.dialogue.finished:
                self.observe()
                self.observe()
                self.f.dialogue.advance(skip_pages=True)
            self.assertEqual([k for k in self.events.pending if not k.startswith("ui_")], cues)
            self.baseline()

    def test_doors_and_rifts(self):
        f = self.f
        f.story.start_chapter2()
        self.baseline()
        f.open("door_t7")
        self.check("world_door_locked")
        f.story.enter_t0()
        self.check("world_door_open")
        self.g.enter_space("D1")
        self.baseline()
        f.open("d1_cabinet")
        self.check("ui_select")
        f.ui.confirm_rift()
        self.check("world_rift")
        self.g.current_scene = "chapter_2_end"
        self.baseline()
        f.story.start_scene_15()
        self.check("world_chapter_bridge")

    def test_chapter_two_priority_and_demo(self):
        self.g.demo_mode = True
        self.g.solve_puzzle("t7_circuit")
        self.g.complete_event("t7_circuit_completed")
        self.g.add_item("photo_1")
        self.check("ch2_electric_panel")
        self.f.story.complete_t7_rubbing()
        self.check("ch2_rubbing")
        self.g.solve_puzzle("t3_time_capsule")
        self.g.add_item("past_fragment")
        self.check("ch2_time_capsule")
        self.g.complete_event("t3_capsule_opened")
        self.check()

    def test_item_and_puzzle(self):
        self.g.add_item("photo_1")
        self.assertFalse(self.g.add_item("d_palm"))
        self.check("ui_item_get")
        self.g.add_item("photo_1")
        self.check()
        self.f.puzzle.last_result = {"status": "wrong"}
        self.check("ui_invalid")
        self.g.solve_puzzle("chapter1_password")
        self.g.add_item("past_fragment")
        self.check("ui_puzzle_clear")
        self.g.solve_puzzle("chapter1_password")
        self.check()

    def test_mechanisms(self):
        m = self.g.chapter3_mechanisms
        self.g.enter_space("D3")
        self.baseline()
        for expected in (("ch3_drain_chain", "ch3_drain_empty"), ("ui_select",), ("ch3_drain_chain",)):
            self.assertTrue(m.operate(self.g, "d_valve", m.view(self.g, "d_valve")[1]))
            self.check(*expected)
        self.g.enter_space("D1")
        self.g.add_item("d_handle")
        self.baseline()
        self.assertFalse(m.operate(self.g, "d_sink", "invalid"))
        self.check()
        m.operate(self.g, "d_sink", m.view(self.g, "d_sink")[1])
        self.check("ch3_handle_fit")
        m.operate(self.g, "d_sink", m.view(self.g, "d_sink")[1])
        self.check("ui_select")
        self.g.enter_space("D3")
        self.baseline()
        m.operate(self.g, "d_valve", m.view(self.g, "d_valve")[1])
        self.check("ch3_power_ready")

    def test_timer_count_and_bad_end(self):
        g = self.g
        g.enter_space("D2")
        g.collapse.start(5)
        self.baseline()
        g.collapse.update(.1)
        self.check()
        for i in range(4, 0, -1):
            g.collapse.update(1)
            self.check("ch3_timer_tick" if i > 3 else "ch3_timer_critical")
        g.counting = CountingGame()
        self.baseline()
        self.assertTrue(g.counting.submit(2))
        self.check("ch3_count_turn")
        self.assertFalse(g.counting.submit(2))
        self.check()
        g.current_scene = "scene_18_c"
        self.check("ch3_bad_ending")

    def test_day_and_echo(self):
        for scene in ("scene_21_b_wake", "scene_21_b_wax", "scene_21_b_wood"):
            self.g.current_scene = scene
            self.check("c4_day_reset")
        self.f.ui.mode = "echo_station"
        self.f.ui.current_object_id = "c4_echo_door"
        self.check("c4_zero_knock")
        self.g.complete_event("echo_flow_ward")
        self.check("c4_reverse_water")
        self.g.add_item("echo_trace")
        self.check("ch2_rubbing")

    def timing(self, beat):
        t = self.g.timing_calibration = TimingCalibration()
        self.g.game_state = "timing_calibration"
        self.baseline()
        self.assertTrue(t.send(beat))
        return t

    def test_signals_and_cancellation(self):
        t = self.timing(1)
        self.check("c4_signal_send")
        t.update(BEAT_DURATION)
        self.check()
        t.update(BEAT_DURATION)
        self.check("c4_signal_receive")
        for beat in (2, 7, 8):
            t = self.timing(beat)
            t.update(3 * BEAT_DURATION)
            self.check("c4_signal_send", "c4_signal_miss")
            t.update(5)
            self.check()
        t = self.timing(1)
        self.check("c4_signal_send")
        self.g.game_state = "space"
        t.update(5)
        self.check()
        self.g.complete_event("c4_calibrated")
        self.check()
        self.g.complete_event("c4_transferred")
        self.check("c4_link_delivered")

    def test_parkour_edges(self):
        r = self.g.parkour = ParkourManager()
        self.g.game_state = "parkour"
        self.baseline()
        r.update(.03, jump=True)
        self.check("c4_echo_jump")
        r.update(.03, jump=True)
        self.check()
        for _ in range(10):
            r.update(.1)
            self.observe()
        self.check("c4_echo_land")
        r.update(.03, slide=True)
        self.check("c4_echo_slide")
        r._fail("reset")
        self.check("c4_echo_reset")
        r.section = 1
        self.baseline()
        r.time = r.level["cart"]["start"]
        self.check("c4_echo_cart")
        r.section = 2
        r.reset_section()
        self.baseline()
        r.time = r.level["paper"]["opened"]
        self.check("c4_echo_page_open")
        r.x = r.level["goal"]
        r.update(.02)
        self.check("c4_echo_anchor")

    def test_environment_and_channels(self):
        a, g = self.audio, self.g
        g.enter_space("A")
        a.sync(g)
        self.assertEqual(list(a.ambient.values()), ["SFX_ch1_room_tone"])
        g.enter_space("D1")
        m = g.chapter3_mechanisms
        m.tap_open = True
        a.sync(g)
        a.update(.4)
        self.assertEqual(set(a.ambient.values()), {"SFX_ch3_tap_water", "SFX_ch3_ventilator"})
        a.channels[1].play.reset_mock()
        self.assertTrue(a.play_sfx("SFX_ui_select"))
        self.mixer.music.play.assert_called_once_with(-1)
        a.channels[4].play.assert_called_once()
        a.set_focus(False)
        a.set_focus(True)
        a.channels[1].unpause.assert_called_once()
        m.drain_open = True
        a.sync(g)
        self.assertEqual(list(a.ambient.values()), ["SFX_ch3_tap_water"])
        a.channels[1].play.assert_not_called()
        m.drain_open = False
        g.enter_space("D2")
        a.sync(g)
        self.assertEqual(list(a.ambient.values()), ["SFX_ch3_d2_machine"])
        g.enter_space("D3")
        a.sync(g)
        self.assertFalse(a.ambient)

    def test_mute_and_reset(self):
        a = self.audio
        a.set_muted(True)
        self.g.add_item("d_handle")
        self.observe()
        self.events.flush(a)
        a.set_muted(False)
        self.check()
        self.g.complete_event("d_handle_installed")
        self.g.solve_puzzle("t7_circuit")
        self.baseline()
        self.check()
        self.g.add_item("photo_1")
        self.check("ui_item_get")

    def test_missing_sfx(self):
        key = "SFX_ui_select"
        a = AudioManager(self.mixer, {key: dict(TRACKS[key], path="missing/audio.mp3")})
        with self.assertLogs(level="WARNING") as logs:
            for _ in range(3):
                self.assertFalse(a.play_sfx(key))
        self.assertEqual(len(logs.output), 1)
        self.assertIn(key, logs.output[0])
        self.assertIn("audio.mp3", logs.output[0])

    def test_steps(self):
        for fps in (30, 60, 120):
            self.baseline()
            for _ in range(fps * 2):
                self.events.walk(1/fps, True)
            self.assertEqual(self.events.pending, ["world_step_a", "world_step_b"] * 3)
            self.events.pending.clear()
            self.events.walk(.19, False)
            self.events.walk(.31, True)
            self.check()

    def test_main_loop(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        runner.run_loop(lambda d: self.frames(d, runner))

    def frames(self, d, runner):
        yield []
        a = d["audio"]
        a.play_sfx = Mock(wraps=a.play_sfx)
        yield runner.click(runner.last["menu_buttons"]["settings"])
        a.play_sfx.assert_called_once_with("SFX_ui_select")
        a.play_sfx.reset_mock()
        yield runner.click(pygame.Rect(1, 1, 1, 1))
        yield []
        a.play_sfx.assert_not_called()
        yield runner.key(pygame.K_ESCAPE)
        a.play_sfx.assert_called_once_with("SFX_ui_back")
        a.play_sfx.reset_mock()
        d["apply_developer_preset"]("chapter3_d3_ready")
        yield []
        yield []
        a.play_sfx.assert_not_called()
        d["apply_developer_preset"]("chapter1_space_a")
        yield []
        yield []
        self.assertIn("SFX_ch1_room_tone", a.ambient.values())
        d["interaction_controller"].open_object("mirror")
        yield []
        yield []
        a.play_sfx.assert_called_once_with("SFX_ch1_mirror_glitch")
        yield runner.key(pygame.K_ESCAPE)
        a.play_sfx.assert_called_with("SFX_ui_back")
        a.play_sfx.reset_mock()
        d["clock"] = Mock(tick=Mock(return_value=40))
        yield runner.key(pygame.K_d)
        for _ in range(8):
            yield []
        self.assertIn(("SFX_world_step_a",), [c.args for c in a.play_sfx.call_args_list])
        yield [pygame.event.Event(pygame.KEYUP, key=pygame.K_d)]
        a.play_sfx.reset_mock()
        d["start_chapter2_demo"]()
        yield []
        self.assertFalse(a.ambient)
        a.play_sfx.assert_not_called()
        d["story_manager"].complete_t7_rubbing()
        yield []
        a.play_sfx.assert_called_once_with("SFX_ch2_rubbing")
    def test_actual_circuit(self):
        f = self.f
        self.g.complete_event("t7_unlocked")
        f.story.enter_t7()
        f.finish()
        self.baseline()
        f.solve_circuit()
        self.check()
        f.advance_puzzle_success("t7_circuit")
        self.check("ch2_electric_panel")

    def test_loaded_d1(self):
        import json
        from managers import save_manager

        g = self.g
        g.chapter = 2
        g.current_scene = "exploration"
        g.enter_space("D1")
        g.complete_event("d_handle_installed")
        g.chapter3_mechanisms.tap_open = True
        with patch.object(save_manager, "_write_slot") as write:
            save_manager.save_game(g, 1)
            data = json.loads(json.dumps(write.call_args.args[1]))
        g.reset_game()
        self.baseline()
        with patch.object(save_manager, "_read_slot", return_value=data):
            self.assertTrue(save_manager.load_game(g, 1))
        self.events.reset()
        self.audio.sync(g)
        self.check()
        self.assertIn("SFX_ch3_tap_water", self.audio.ambient.values())

    def test_real_channels(self):
        self.g.enter_space("D1")
        self.g.chapter3_mechanisms.tap_open = True
        a = AudioManager()
        self.addCleanup(a.stop_all)
        a.sync(self.g)
        a.update(.3)
        self.assertTrue(a.play_sfx("SFX_ch3_bad_ending"))
        self.assertTrue(pygame.mixer.music.get_busy())
        for i in (1, 2, 4):
            self.assertTrue(a.channels[i].get_busy())
        a.set_volume(50)
        self.assertAlmostEqual(a.channels[1].get_volume(), .135, delta=.01)
        self.assertAlmostEqual(a.channels[4].get_volume(), .29, delta=.01)
        a.set_volume(0)
        self.assertEqual(a.channels[4].get_volume(), 0)

    def test_navigation(self):
        from controllers.navigation_controller import NavigationController
        from managers.interaction_target_manager import InteractionTargetManager
        from managers.map_manager import MapManager
        from managers.pathfinding_manager import PathfindingManager
        from player import Player

        f = self.f
        self.g.enter_space("D1")
        maps = MapManager(f.layout, f.game_ui, self.g)
        targets = InteractionTargetManager(f.layout, f.game_ui, self.g)
        for size, fps in (((640, 480), 30), ((800, 600), 50), ((1024, 768), 60), ((1200, 900), 90)):
            vp = f.game_ui.get_space_viewport_surface(pygame.Surface(size))
            data = maps.build_space_runtime_data("D1", vp)
            args = (list(data["collision_rects"].values()), data["walkable_polygon"], vp,
                    data["object_rects"], data["interaction_rects"])
            player = Player(0, 0)
            maps.place_player(player, "D1", vp)
            nav = NavigationController(PathfindingManager(f.game_ui), player, self.g, targets, Mock())
            target = max(data["object_rects"].values(), key=lambda r: player.position.distance_to(r.center))
            nav.navigate_to_click(target.center, vp, *args[:2], *args[3:])
            self.baseline()
            for _ in range(5 * fps):
                before = player.position.copy()
                nav.update_player(1/fps, set(), *args)
                self.events.walk(1/fps, before != player.position)
                if player.mouse_target is None:
                    break
            self.assertIn("world_step_a", self.events.pending, size)
            self.assertIsNone(player.mouse_target)
            self.events.pending.clear()
            for _ in range(fps):
                before = player.position.copy()
                nav.update_player(1/fps, set(), *args)
                self.events.walk(1/fps, before != player.position)
            self.check()

