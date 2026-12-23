"""T+7 任務順序、過去房門及舊存檔修復。"""
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path
from tempfile import gettempdir
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from test import test_chapter2_flow as flow
from controllers.hotbar_controller import HotbarController
from game_states import DIALOGUE, SPACE, SUCCESS
from managers import save_manager
from managers.game_manager import GameManager, T3_ASH_ITEMS, T7_UNLOCK_MESSAGE
from ui.terminal_readings import MESSAGE_PREFIX, terminal_readings

pygame = flow.pygame


class Chapter2ProgressionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()

    def set_task_facts(self, game, fragment, rubbing, letter):
        if fragment:
            game.solve_puzzle("t7_desk_drawer")
            game.discover_item("future_fragment")
            game.complete_event("t7_fragment_confirmed")
        if rubbing:
            game.complete_event("t7_rubbing_completed")
            game.learn_knowledge("number_0347")
        if letter:
            game.complete_event("t7_letter_read")
            game.learn_knowledge("future_age_14")

    def test_eight_requirement_combinations_and_inconsistent_records(self):
        f = self.f
        for facts in product((False, True), repeat=3):
            with self.subTest(facts=facts):
                game = GameManager()
                f.build(game)
                game.enter_space("CH2_CORRIDOR")
                self.set_task_facts(game, *facts)
                game.complete_event("t3_unlocked")  # 即使舊版旗標過早成立也不能通行
                self.assertEqual(game.t7_requirements_met(), all(facts[:2]))
                self.assertEqual(f.story.is_time_door_unlocked("T3"), all(facts[:2]))
        for field, value in (("knowledge", "number_0347"), ("knowledge", "future_age_14"),
                             ("story_events", "t7_rubbing_completed"), ("story_events", "t7_letter_read"),
                             ("story_events", "t7_fragment_confirmed"), ("solved_puzzles", "t7_desk_drawer"),
                             ("discovered_items", "future_fragment")):
            with self.subTest(field=field, value=value):
                game = GameManager()
                self.set_task_facts(game, True, True, True)
                getattr(game, field).remove(value)
                self.assertEqual(game.t7_requirements_met(), value in ("future_age_14", "t7_letter_read", "t7_fragment_confirmed", "future_fragment"))

    def drawer(self):
        f = self.f
        f.open("t7_desk")
        f.click("t7_desk_drawer")
        f.set_dial_password("307")
        f.click("confirm")
        if f.game.has_item("rubbing_paper"):  # 舊版已取得紙的路線
            f.expect_dialogue("t7_desk_drawer")
            f.read_current_dialogue()
            self.assertEqual(f.game.inventory.count("rubbing_paper"), 1)
            self.assertFalse(f.ui.is_open())
        else:
            f.advance_puzzle_success("t7_desk_drawer")
        self.assertFalse(f.game.has_event("t7_fragment_confirmed"))
        self.assertFalse(f.story.is_time_door_unlocked("T3"))
        if f.ui.mode == "item_notification":
            f.acknowledge_rewards("rubbing_paper")
        self.assertTrue(f.game.has_item("rubbing_paper"))
        self.assertFalse(f.game.has_event("t7_fragment_confirmed"))
        self.assertFalse(f.game.has_item("future_fragment"))

    def rub(self):
        f = self.f
        f.open("t7_broken_bed")
        f.expect_dialogue("scene_11_rubbing")
        for _ in range(3):
            f.dialogue.complete_current_line()
            f.advance()
        self.assertEqual(f.ui.notification["item_id"], "rubbing_paper_after_codex")
        self.assertFalse(f.story.is_time_door_unlocked("T3"))
        f.click("ok")
        f.read_current_dialogue()

    def read_letter(self, *, collect=True):
        f = self.f
        unlocked = f.story.is_time_door_unlocked("T3")
        if collect:
            f.open("t7_desk")
            f.click("t7_letter")
            self.assertEqual(f.ui.notification["item_id"], "t7_letter")
            f.click("ok")
            f.click("close")
            self.assertFalse(f.game.has_event("t7_letter_read"))
        HotbarController(f.game, f.game_ui, f.ui, f.interaction).open_item("t7_letter")
        f.expect_dialogue("scene_11_letter")
        self.assertEqual(f.ui.mode, "readable")
        f.read_current_dialogue()
        self.assertEqual(f.story.is_time_door_unlocked("T3"), unlocked)
        self.assertTrue(f.game.t7_letter_is_read())
        f.click("close")

    def finish_unlock_dialogue(self):
        f = self.f
        f.expect_dialogue("scene_11_fragment")
        self.assertFalse(f.game.has_event("t7_completed"))
        self.assertFalse(f.story.is_time_door_unlocked("T3"))
        f.read_current_dialogue()
        self.assertTrue(f.game.has_event("t7_completed"))
        self.assertTrue(f.story.is_time_door_unlocked("T3"))
        f.interaction.finish_interaction_sequence()
        self.assertEqual(sum(call.args[0] == "scene_11_fragment"
                             for call in f.dialogue.start.call_args_list), 1)

    def test_six_orders_use_real_interactions_and_preserve_dialogues(self):
        f = self.f
        for order in permutations(("drawer", "rub", "read_letter")):
            with self.subTest(order=order):
                f.build(GameManager())
                f.game.enter_space("T7")
                f.game.current_scene = "scene_11_t7"
                f.game.complete_event("t7_circuit_completed")
                for item in ("pencil", "rubbing_paper"):
                    f.game.add_item(item)
                for task in order:
                    getattr(self, task)()
                    if not f.game.t7_requirements_met():
                        self.assertEqual(f.game.game_state, SPACE)
                        self.assertFalse(f.game.has_event("t7_completed"))
                        self.assertFalse(f.story.is_time_door_unlocked("T3"))
                    elif not f.game.has_event("t7_completed"):
                        self.finish_unlock_dialogue()
                self.assertTrue(f.story.is_time_door_unlocked("T3"))
                self.assertEqual([call.args[0] for call in f.dialogue.start.call_args_list].count("scene_11_letter"), 1)
                self.assertEqual([call.args[0] for call in f.dialogue.start.call_args_list].count("scene_11_rubbing"), 1)

    def test_original_drawer_first_route_and_early_fragment_placement(self):
        f = self.f
        f.story.start_chapter2_demo()
        f.play_chapter2_to_t7()
        self.drawer()
        f.open("t7_exit_door")
        f.click("leave")
        f.open("ch2_terminal")
        buttons = f.ui.draw(self.screen, (0, 0))
        self.assertNotIn("fragment:future_fragment", buttons)
        self.assertTrue(f.interaction.start_anchor_drag(buttons, buttons["fragment:present_fragment"].center))
        f.interaction.finish_anchor_drag(buttons, buttons["slot:present"].center)
        f.click("close")
        f.open("door_t3")
        self.assertEqual(f.dialogue.lines[-1]["text"], "還沒到時候。")
        f.read_current_dialogue()
        self.assertEqual(f.game.current_space, "CH2_CORRIDOR")
        self.assertTrue(all(f.game.has_item(item) for item in ("pencil", "rubbing_paper")))
        self.assertFalse(f.game.has_event("t3_items_turned_to_ash"))
        f.open("door_t7")
        f.read_current_dialogue()
        self.assertEqual(f.game.current_space, "T7")
        self.rub()
        self.finish_unlock_dialogue()
        self.assertEqual(f.puzzle.anchor_slots["present"], "present_fragment")
        self.assertIsNone(f.puzzle.anchor_slots["future"])

    def test_unread_letter_can_be_read_after_visiting_t3(self):
        f = self.f
        for demo in (False, True):
            with self.subTest(demo=demo):
                f.build(GameManager())
                if demo:
                    f.story.start_chapter2_demo()
                else:
                    f.story.start_chapter2()
                f.play_chapter2_to_t7()
                if demo:
                    f.open("t7_desk")
                    f.click("t7_letter")
                    f.click("ok")
                    f.click("close")
                self.drawer()
                self.assertFalse(f.story.is_time_door_unlocked("T3"))
                self.rub()
                self.finish_unlock_dialogue()
                f.open("t7_exit_door")
                f.click("leave")
                f.open("door_t3")
                f.read_current_dialogue()
                f.expect_dialogue("scene_12_warning")
                f.read_current_dialogue()
                f.expect_dialogue("scene_12_entry")
                f.read_current_dialogue()
                self.assertEqual(f.game.current_space, "T3")
                self.assertFalse(f.game.has_knowledge("future_age_14"))
                self.assertFalse(f.game.has_item("t7_letter"))
                f.open("t3_exit_door")
                f.click("leave")
                f.open("door_t7")
                f.read_current_dialogue()
                self.assertEqual(f.game.current_space, "T7")
                self.assertFalse(f.game.has_item("t7_letter"))
                self.read_letter()

    def test_ready_legacy_saves_unlock_through_dialogue(self):
        for read in (False, True):
            game = GameManager()
            game.chapter = 2
            game.enter_space("CH2_CORRIDOR")
            game.current_scene = "scene_09_corridor"
            self.set_task_facts(game, True, True, read)
            restored = self.load_payload(self.payload(game))
            self.f.build(restored)
            self.f.interaction.finish_interaction_sequence()
            self.finish_unlock_dialogue()
            self.assertEqual(restored.t7_letter_is_read(), read)

    def test_stale_unlock_is_rejected_by_door_warning_marker_and_terminal(self):
        f, game = self.f, self.f.game
        game.enter_space("CH2_CORRIDOR")
        game.current_scene = "scene_09_corridor"
        self.set_task_facts(game, True, False, True)
        game.complete_event("t3_unlocked")
        game.learn_knowledge(MESSAGE_PREFIX + "two:" + T7_UNLOCK_MESSAGE)
        for item in T3_ASH_ITEMS:
            game.add_item(item)
        f.open("door_t3")
        self.assertEqual(f.dialogue.lines[-1]["text"], "還沒到時候。")
        f.read_current_dialogue()
        self.assertEqual(f.game_ui._get_interaction_marker_asset(game, "door_t3"), "markers.locked_door")
        self.assertNotIn("guide_arrows", f.layout["spaces"]["CH2_CORRIDOR"])
        self.assertNotIn("S09", terminal_readings(game))
        self.assertFalse(f.story.request_enter_t3())
        self.assertFalse(f.story.enter_t3())
        f.story.start_dialogue("scene_12_warning", after_action="enter_t3")
        f.read_current_dialogue()
        self.assertEqual((game.current_space, game.game_state), ("CH2_CORRIDOR", SPACE))
        self.assertTrue(set(T3_ASH_ITEMS) <= set(game.inventory))
        self.assertFalse(game.has_event("scene_12_entered_once"))
        self.assertFalse(game.has_event("t3_items_turned_to_ash"))

    def legacy_game(self, *, burned=True):
        game = GameManager()
        game.chapter = 2
        game.enter_space("T3" if burned else "T7")
        game.current_scene = "scene_12_t3" if burned else "scene_11_t7"
        game.solve_puzzle("t7_desk_drawer")
        game.add_item("future_fragment")
        game.add_item("present_fragment")
        for event in ("t7_completed", "t3_unlocked", "t7_unlocked", "t7_circuit_completed",
                      "scene_11_entered_once", "ch2_terminal_rules_seen"):
            game.complete_event(event)
        if burned:
            game.complete_event("scene_12_entered_once")
            game.complete_event("t3_items_turned_to_ash")
        return game

    def payload(self, game, session=None):
        with patch.object(save_manager, "_write_slot") as write:
            save_manager.save_game(game, 1, session=session)
        return deepcopy(write.call_args.args[1])

    def load_payload(self, payload, session=None):
        game = GameManager()
        with (patch.object(save_manager, "_read_slot", return_value=deepcopy(payload)),
              patch.object(save_manager, "_write_slot") as write):
            self.assertTrue(save_manager.load_game(game, 1, restored_session=session))
            write.assert_not_called()
        return game

    def test_old_early_unlock_and_queued_dialogues_are_repaired_in_memory(self):
        game = self.legacy_game(burned=False)
        game.game_state = DIALOGUE
        game.add_item("pencil")
        for scene, action in (("scene_11_fragment", "return_to_space"),
                              ("time_door_T3", "request_t3_from_door"),
                              ("scene_12_warning", "enter_t3")):
            with self.subTest(scene=scene):
                session = {}
                raw = self.payload(game, {"dialogue": {"id": scene, "after_action": action}})
                restored = self.load_payload(raw, session)
                self.assertEqual((restored.current_space, restored.game_state), ("T7", SPACE))
                self.assertNotIn("dialogue", session)
                self.assertFalse(restored.has_event("t7_completed"))
                self.assertFalse(restored.has_event("t3_unlocked"))
                self.assertFalse(restored.has_event("t7_fragment_confirmed"))
                self.assertEqual(restored.inventory, game.inventory)
                self.assertEqual(restored.solved_puzzles, game.solved_puzzles)

    def test_ash_recovery_requires_item_history_and_is_idempotent(self):
        for tools, letter in product((False, True), repeat=2):
            with self.subTest(tools=tools, letter=letter):
                game = self.legacy_game()
                if tools:
                    game.discover_item("pencil")
                    game.solve_puzzle("t0_child_safe")
                if letter:
                    game.discover_item("t7_letter")
                raw = self.payload(game)
                raw.pop("flower_version")  # 舊版拓印紙來自兒童保險箱
                restored = self.load_payload(raw)
                expected = ({"pencil", "rubbing_paper"} if tools else set()) | ({"t7_letter"} if letter else set())
                self.assertEqual(set(restored.inventory) & set(T3_ASH_ITEMS), expected)
                self.assertEqual(restored.knowledge, game.knowledge)
                self.assertEqual(restored.current_space, "T3")
                self.assertTrue(restored.has_event("t3_ash_repair_pending"))
                self.assertEqual(self.load_payload(raw).inventory, restored.inventory)
                self.assertEqual(self.load_payload(self.payload(restored)).inventory, restored.inventory)

    def test_normal_and_finished_chapter_saves_keep_existing_progress(self):
        for chapter in (2, 3, 4):
            with self.subTest(chapter=chapter):
                game = self.legacy_game()
                game.chapter = chapter
                if chapter == 2:
                    self.set_task_facts(game, False, True, True)
                else:
                    game.current_space = None
                    game.current_scene = "chapter_2_end" if chapter == 3 else "intro"
                game.discover_item("pencil")
                restored = self.load_payload(self.payload(game))
                self.assertEqual(restored.inventory, game.inventory)
                self.assertEqual(restored.knowledge, game.knowledge)
                self.assertEqual(set(restored.story_events) - {"t7_fragment_confirmed"}, set(game.story_events))
                self.assertTrue(restored.is_time_door_unlocked("T3"))
        game = self.legacy_game()
        game.complete_event("chapter_2_completed")
        self.assertEqual(self.load_payload(self.payload(game)).story_events, game.story_events)

    def test_repaired_save_can_finish_chapter_and_does_not_overwrite_original(self):
        f = self.f
        game = self.legacy_game()
        for item in T3_ASH_ITEMS:
            game.discover_item(item)
        directory = Path(gettempdir()) / f"i2p-progression-{uuid4().hex}"
        directory.mkdir()
        self.addCleanup(directory.rmdir)
        self.addCleanup((directory / "slot_1.json").unlink, missing_ok=True)
        self.addCleanup((directory / "slot_2.json").unlink, missing_ok=True)
        with (patch.object(save_manager, "SAVE_DIR", directory),
              patch.object(save_manager, "LEGACY_SAVE_PATH", directory / "legacy.json")):
            save_manager.save_game(game, 1)
            original = save_manager.get_save_path(1).read_bytes()
            restored = GameManager()
            self.assertTrue(save_manager.load_game(restored, 1))
            self.assertEqual(save_manager.get_save_path(1).read_bytes(), original)
            save_manager.save_game(restored, 2)
            recovered = GameManager()
            self.assertTrue(save_manager.load_game(recovered, 2))
            f.build(recovered)
            f.open("t3_exit_door")
            f.click("leave")
            f.open("door_t7")
            f.read_current_dialogue()
            self.rub()
            self.finish_unlock_dialogue()
            self.read_letter(collect=False)
            f.open("t7_exit_door")
            f.click("leave")
            f.open("door_t3")
            f.read_current_dialogue()
            f.expect_dialogue("scene_12_warning")
            f.read_current_dialogue()
            self.assertEqual((recovered.current_space, recovered.game_state), ("T3", SPACE))
            self.assertFalse(any(call.args[0] == "scene_12_entry" for call in f.dialogue.start.call_args_list))
            self.assertFalse(set(T3_ASH_ITEMS) & set(recovered.inventory))
            self.assertTrue(set(T3_ASH_ITEMS) <= set(recovered.discovered_items))
            self.assertFalse(recovered.has_event("t3_ash_repair_pending"))
            self.assertTrue(all(recovered.has_knowledge(key) for key in ("number_0347", "future_age_14")))
            f.play_t3_to_anchor()
            f.open("door_d")
            f.click("enter")
            f.read_current_dialogue()
            self.assertEqual((recovered.current_scene, recovered.game_state), ("chapter_2_end", SUCCESS))
            self.assertEqual(save_manager.get_save_path(1).read_bytes(), original)
