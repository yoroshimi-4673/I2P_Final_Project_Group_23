import pygame
from unittest import TestCase
from unittest.mock import patch

from controllers.button_focus import ButtonFocus
from controllers.developer_controller import DeveloperController
from game_states import GAME_OVER, PASSWORD, SPACE
from managers import save_manager as saves
from managers.game_manager import ANCHOR_FRAGMENT_TARGETS
from managers.sixty_seven_manager import Race
from test import test_chapter2_flow as flow, test_egg_integration as eggs

AGE = "anchor_age_verification"


class FinalPolish03(TestCase):
    @classmethod
    def setUpClass(cls):
        flow.Chapter2FlowTests.setUpClass()
        cls.addClassCleanup(flow.Chapter2FlowTests.tearDownClass)

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.setUp()
        self.g = self.f.game
        self.dev = DeveloperController(self.g, self.f.story, self.f.interaction, enabled=True)

    def test_wall_across_rooms_and_load(self):
        f, g = self.f, self.g
        self.dev._chapter2_scene13_age()
        self.assertTrue(g.anchor_fragments_are_placed())
        self.assertFalse(set(ANCHOR_FRAGMENT_TARGETS).intersection(g.inventory))
        frame = pygame.Surface((800, 600))

        def verify(height):
            frame.fill("black")
            f.ui.draw_white_wall(frame)
            self.assertEqual(sum(frame.get_at((400, y)).r > 0 for y in range(600)), height * 2)

        with patch.object(pygame.time, "get_ticks", return_value=0) as clock:
            verify(0)
            clock.return_value = 300
            verify(45)
            f.puzzle.multi_input = {"past": "4", "present": "7", "future": "13"}
            f.interaction.submit_puzzle()
            verify(45)
            f.ui.close()
            clock.return_value = 450
            verify(75)
            clock.return_value = 600
            for room in ("T0", "T3", "T7", "CH2_CORRIDOR"):
                with self.subTest(room=room):
                    g.enter_space(room)
                    verify(105)
                    payload = dict(current_space=room, game_state=SPACE,
                                   scene13_anchor_slots=g.scene13_anchor_slots.copy(),
                                   puzzle_attempts=g.puzzle_attempts.copy())
                    with patch.object(saves, "_read_slot", return_value=payload):
                        self.assertTrue(saves.load_game(g, 1))
                    f.ui.wall_transition = None
                    verify(105)
                    self.assertTrue(g.anchor_fragments_are_placed())
                    self.assertFalse(set(ANCHOR_FRAGMENT_TARGETS).intersection(g.inventory))
            g.solve_puzzle(AGE)
            g.scene13_anchor_slots["past"] = None
            verify(105)
            g.scene13_anchor_slots["past"] = "past_fragment"
            verify(0)

    def test_legacy_failure_and_checkpoint_guard(self):
        for state in (PASSWORD, GAME_OVER):
            with self.subTest(state=state):
                raw = dict(current_space="CH2_CORRIDOR", game_state=state,
                           scene13_anchor_slots={v: k for k, v in ANCHOR_FRAGMENT_TARGETS.items()},
                           puzzle_attempts={AGE: 0, "t3_time_capsule": 2},
                           inventory=["d67_medal", "watering_can"], solved_puzzles=["t0_diary_restore"],
                           game_over_reason="white_wall_consumed_corridor")
                with patch.object(saves, "_read_slot", return_value=raw):
                    self.assertTrue(saves.load_game(self.g, 1))
                self.assertEqual(self.g.game_state, GAME_OVER)
                with patch.object(saves, "_write_slot") as write:
                    with self.assertRaises(ValueError):
                        saves.save_game(self.g, 1)
                    write.assert_not_called()
                self.assertTrue(self.f.interaction.retry_challenge())
                self.assertEqual(self.f.ui.mode, "multi_input")
                self.assertEqual(self.g.puzzle_attempts, {"t3_time_capsule": 2})
                self.assertEqual(self.g.inventory, ["d67_medal", "watering_can"])
                self.assertTrue(self.g.is_puzzle_solved("t0_diary_restore"))
                self.assertTrue(self.g.anchor_fragments_are_placed())
                self.assertFalse(self.f.interaction.retry_challenge())

    def test_race_limits_and_retries(self):
        now = 0
        race = Race(lambda: now)
        now = 390
        race.update()
        for number, limit in enumerate((10000, 8000, 6700), 1):
            for delta, expected in ((0, "computer"), (-5, "tie"), (4, "tie"), (5, "computer"), (-6, "player")):
                with self.subTest(number=number, delta=delta):
                    race.start()
                    self.assertEqual((race.round_number, race.computer_ms, race.next_digit), (number, limit, 6))
                    now += 2999
                    race.press(6)
                    self.assertEqual((race.phase, race.correct_count), ("countdown", 0))
                    now += 1
                    if delta:
                        race.press(7)
                        now += limit + delta - 670
                    else:
                        now += limit
                    for i in range(67):
                        race.press(6 + i % 2)
                    self.assertEqual(race.result, expected)
                    self.assertEqual(race.correct_count, 67 if delta else 0)
                    self.assertEqual(race.champion, expected == "player" and number == 3)
        race.cancel()
        self.assertEqual((race.phase, race.round_number, race.correct_count), ("closed", 1, 0))

    def test_result_focus(self):
        focus = ButtonFocus()
        screen = pygame.Surface((800, 600))
        race = Race()
        self.f.interaction.race = race
        self.f.ui.mode = "sixty_seven"
        self.f.ui.result = {"race": race}
        for number in range(1, 4):
            race.phase, race.round_number, race.result = "result", number, "player"
            buttons = self.f.interaction.focus_targets(self.f.ui.draw(screen, (-1, -1)))
            self.assertEqual(set(buttons), {"start", "leave"})
            for key in (pygame.K_RIGHT, pygame.K_RETURN):
                focus.press(pygame.event.Event(pygame.KEYDOWN, key=key))
            self.assertEqual(focus.resolve(screen, number, buttons, "start"), "leave")
            for key in (pygame.K_LEFT, pygame.K_RETURN):
                focus.press(pygame.event.Event(pygame.KEYDOWN, key=key))
            self.assertEqual(focus.resolve(screen, number, buttons, "start"), "start")


class WallLayer(TestCase):
    def test_scene_layer_order(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)

        def frames(d):
            yield []
            d["jump_to_gm_stage"]("chapter2_scene13_age")
            ui = d["interaction_ui"]
            order = []
            def watch(obj, name):
                draw = getattr(obj, name)
                def wrapped(*args, **kw):
                    order.append(name)
                    return draw(*args, **kw)
                self.enterContext(patch.object(obj, name, wrapped))
            watch(ui, "draw_white_wall")
            watch(ui, "draw_multi_input")
            watch(d["game_ui"], "draw_settings_overlay")
            yield []
            self.assertEqual(order, ["draw_multi_input", "draw_white_wall"])
            for _ in range(3):
                d["puzzle_controller"].multi_input = {"past": "4", "present": "7", "future": "13"}
                d["interaction_controller"].submit_puzzle()
            order.clear()
            yield []
            self.assertEqual(order, ["draw_white_wall", "draw_multi_input"])
            d["ui_overlay"] = "settings"
            order.clear()
            yield []
            self.assertEqual(order, ["draw_white_wall", "draw_settings_overlay"])

        runner.run_loop(frames)


class GameOverReturn(TestCase):
    def test_safe_return_and_reload(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)

        def frames(d):
            yield []
            runner.addCleanup(saves.get_thumbnail_path(1).unlink, missing_ok=True)
            c, g, p = d["save_controller"], d["game"], d["player"]
            action = d["handle_save_action"]
            for preset, key in (("chapter1_space_c", "chapter1_password"),
                                ("chapter2_t3_capsule_found", "t3_time_capsule"),
                                ("chapter2_scene13_age", AGE)):
                action(("new", 1))
                getattr(d["developer_controller"], "_" + preset)()
                yield []
                d["interaction_ui"].close()
                p.direction = 2
                location = (g.current_space, p.rect.topleft, p.direction)
                g.game_state = GAME_OVER
                g.game_over_reason = d["puzzle_manager"].puzzles[key]["failure"]["reason"]
                g.puzzle_attempts[key] = 0
                g.puzzle_attempts["other"] = 2
                yield []
                buttons = d["draw_game_over"]((-1, -1))
                self.assertEqual(set(buttons), {"menu"})
                yield runner.click(buttons["menu"])
                self.assertEqual(c.mode, "return")
                action(c.activate("no"))
                self.assertEqual(g.game_state, GAME_OVER)
                self.assertIsNone(d["ui_overlay"])
                d["open_game_save"](return_after_save=True)
                c.activate("save")
                c.activate(1)
                with patch.object(saves, "_write_slot", side_effect=OSError):
                    action(c.activate("yes"))
                self.assertEqual((c.mode, g.game_state), ("error", GAME_OVER))
                c.activate("yes")
                c.activate(1)
                action(c.activate("yes"))
                self.assertIsNone(c.mode)
                self.assertEqual((g.game_state, g.puzzle_attempts[key]), (GAME_OVER, 0))
                self.assertEqual(d["ui_screen"], d["UI_MENU"])
                c.open_start()
                c.activate("load")
                c.activate(1)
                with patch.object(saves, "_write_slot") as write:
                    action(c.activate("yes"))
                    yield []
                    write.assert_not_called()
                self.assertEqual((g.current_space, p.rect.topleft, p.direction), location)
                self.assertEqual(g.game_state, PASSWORD if key == AGE else SPACE)
                self.assertIsNone(g.game_over_reason)
                self.assertEqual(g.puzzle_attempts, {"other": 2})
                if key == AGE:
                    self.assertTrue(g.anchor_fragments_are_placed())
                    self.assertEqual(d["interaction_ui"].mode, "multi_input")
                    self.assertEqual(d["puzzle_manager"].get_failure_stage(AGE), "far")
                    self.assertFalse(set(ANCHOR_FRAGMENT_TARGETS).intersection(g.inventory))
                saves.delete_save(1)
        runner.run_loop(frames)
