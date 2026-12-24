"""FLOWER-01 time rooms, real collection paths and isolated slot migration."""
import json
from itertools import product
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4
from unittest import TestCase
from unittest.mock import patch

from managers import save_manager as saves
from managers.game_manager import GameManager, T3_ASH_ITEMS
from managers.interaction_manager import search_object
from mechanisms.chapter2_time import Chapter2Time, DIARY_PAGES, ITEM_SOURCE, PlantState
from test import test_chapter2_flow as flow


class TimeTests(TestCase):
    def test_all_room_pairs_and_exemptions(self):
        rooms = ("T3", "T0", "T7")
        samples = ("t3_knife", "pencil", "t7_letter")
        exempt = ("past_fragment", "present_fragment", "future_fragment", "t0_nailong_plush",
                  "t0_nailong_badge", "ch2_basketball_genius", "photo_1", "d_handle")
        for source, target in product(range(3), repeat=2):
            with self.subTest(source=source, target=target):
                g = GameManager()
                g.enter_space(rooms[source])
                item = samples[source]
                for key in (*exempt, item):
                    if key == "ch2_basketball_genius":
                        g.grant_achievement(key)
                    else:
                        g.add_item(key)
                g.learn_knowledge("number_0347")
                for neutral in ("CH2_CORRIDOR", "CH2_RETRO", "D1"):
                    g.enter_space(neutral)
                    self.assertTrue(g.has_item(item))
                g.enter_space(rooms[target])
                self.assertEqual(g.has_item(item), source <= target)
                self.assertEqual(item in g.chapter2_time.ashed, source > target)
                self.assertTrue(g.has_discovered_item(item))
                self.assertTrue(set(exempt) <= set(g.inventory))
                self.assertTrue(g.has_knowledge("number_0347"))

    def test_curtains(self):
        time = Chapter2Time()
        self.assertEqual(time.curtains, {"T3": True, "T0": True, "T7": True})
        time.set_curtain("T3", False)
        for room, opened, expected in (
            ("T7", True, (False, False, True)), ("T0", True, (False, True, True)),
            ("T7", False, (False, True, False)), ("T0", True, (False, True, True)),
            ("T3", True, (True, True, True)), ("T0", False, (True, False, False)),
            ("T3", True, (True, True, True)), ("T3", False, (False, False, False)),
        ):
            with self.subTest(room=room, opened=opened):
                time.set_curtain(room, opened)
                self.assertEqual(tuple(time.curtains[k] for k in ("T3", "T0", "T7")), expected)

    def test_care_combinations(self):
        for planted, light, first, shade, second in product((False, True), repeat=5):
            with self.subTest(inputs=(planted, light, first, shade, second)):
                t = Chapter2Time(capsule_open=True)
                self.assertFalse(t.water("T0"))
                t.set_curtain("T3", True)
                if planted:
                    self.assertTrue(t.plant("T3"))
                t.set_curtain("T3", light)
                if first:
                    self.assertEqual(t.water("T3"), planted and light)
                bud = planted and light and first
                t.set_curtain("T0", False)
                self.assertFalse(t.water("T0"))
                t.set_curtain("T0", True)
                if second:
                    self.assertEqual(t.water("T0"), bud)
                self.assertNotEqual(t.plant_state("T7"), PlantState.BLOOMED)
                t.set_curtain("T0", not shade)
                self.assertEqual(t.plant_state("T3"), PlantState.PLANTED if planted else PlantState.EMPTY)
                self.assertEqual(t.plant_state("T0"), PlantState.BUD if bud else PlantState.EMPTY)
                expected = PlantState.BLOOMED if shade and second else PlantState.WILTED
                self.assertEqual(t.plant_state("T7"), expected if bud else PlantState.EMPTY)

    def test_reset_only_plant(self):
        g = GameManager()
        t = g.chapter2_time
        self.assertFalse(t.plant("T3"))
        g.complete_event("t3_capsule_opened")
        self.assertFalse(t.plant("T0"))
        t.set_curtain("T3", False)
        self.assertTrue(t.plant("T3"))
        self.assertFalse(t.water("T3"))
        self.assertFalse(t.plant("T3"))
        self.assertEqual(t.seed_count, 0)
        t.set_curtain("T3", True)
        self.assertTrue(t.water("T3"))
        self.assertFalse(t.water("T3"))
        t.set_curtain("T0", False)
        self.assertFalse(t.water("T0"))
        t.set_curtain("T0", True)
        self.assertTrue(t.water("T0"))
        self.assertFalse(t.water("T0"))
        t.set_curtain("T0", False)
        self.assertEqual(t.plant_state("T7"), PlantState.BLOOMED)
        self.assertFalse(g.has_item("future_fragment"))
        for item in ("pencil", "future_fragment", "t3_note"):
            g.add_item(item)
        g.solve_puzzle("t7_desk_drawer")
        g.complete_event("t7_fragment_confirmed")
        g.enter_space("T3")
        for _ in range(2):
            t.reset_plant()
            self.assertEqual(t.seed_count, 1)
            self.assertFalse(t.planted or t.watered_t3 or t.watered_t0 or any(t.curtains.values()))
            self.assertTrue(t.future_fragment_acquired and g.t7_fragment_was_acquired())
            self.assertEqual(g.inventory, ["future_fragment", "t3_note"])
            self.assertEqual(t.ashed, {"pencil"})
            self.assertTrue(g.has_event("t7_fragment_confirmed"))
        g.reset_game()
        self.assertEqual(g.chapter2_time, Chapter2Time())

    def test_slots_and_migration(self):
        folder = Path(gettempdir()) / f"flower-{uuid4().hex}"
        folder.mkdir()
        self.addCleanup(folder.rmdir)
        self.addCleanup((folder / "slot_1.json").unlink, missing_ok=True)
        with patch.object(saves, "SAVE_DIR", folder):
            g = GameManager()
            for item in ITEM_SOURCE:
                g.add_item(item)
            for page in DIARY_PAGES:
                g.remove_item(page)
            g.solve_puzzle("t0_diary_restore")
            g.complete_event("t3_capsule_opened")
            g.complete_event("t3_items_turned_to_ash")
            g.complete_event("chapter_2_completed")
            g.add_item("future_fragment")
            g.enter_space("T3")
            t = g.chapter2_time
            t.set_curtain("T3", True)
            t.plant("T3")
            t.water("T3")
            t.water("T0")
            t.set_curtain("T0", False)
            saves.save_game(g, 1, validate=True)
            restored = GameManager()
            self.assertTrue(saves.load_game(restored, 1))
            self.assertEqual(restored.chapter2_time, t)
            self.assertEqual(restored.inventory, g.inventory)
            path = saves.get_save_path(1)
            raw = json.loads(path.read_bytes())
            raw["chapter2_time"]["watered_t0"] = "invalid"
            path.write_text(json.dumps(raw), encoding="utf8")
            self.assertFalse(saves.load_game(restored, 1))
            self.assertEqual(restored.chapter2_time, t)
            del raw["chapter2_time"]
            raw["inventory"].append("pencil")
            for chapter in (2, 3, 4):
                with self.subTest(chapter=chapter):
                    raw.update(chapter=chapter, current_scene=f"chapter_{chapter}_end")
                    path.write_text(json.dumps(raw), encoding="utf8")
                    original = path.read_bytes()
                    self.assertTrue(saves.load_game(restored, 1))
                    self.assertEqual(path.read_bytes(), original)
                    self.assertEqual(restored.inventory, raw["inventory"] if chapter == 2 else [])
                    self.assertTrue(set(raw["inventory"]).issubset(restored.discovered_items))
                    self.assertEqual(restored.chapter, chapter)
                    self.assertEqual(restored.current_scene, raw["current_scene"])
                    state = restored.chapter2_time
                    self.assertTrue(state.future_fragment_acquired)
                    self.assertEqual(state.seed_count, 1)
                    self.assertEqual(state.ashed, set(T3_ASH_ITEMS) - {"pencil"})
                    self.assertEqual(state.consumed, set(DIARY_PAGES))


class SourceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        flow.Chapter2FlowTests.setUpClass()
        cls.addClassCleanup(flow.Chapter2FlowTests.tearDownClass)

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.setUp()

    def test_sources_and_repeated_trips(self):
        f, g = self.f, self.f.game
        for puzzle in ("t0_bedside_drawer", "t0_child_safe", "t0_diary_restore", "t7_desk_drawer"):
            g.solve_puzzle(puzzle)
        for item in (*DIARY_PAGES, "pencil", "rubbing_paper", "t0_fixed_diary", "t7_letter"):
            g.add_item(item)
        for page in DIARY_PAGES:
            g.remove_item(page)
        g.complete_event("t7_letter_read")
        g.learn_knowledge("future_age_14")
        g.complete_event("t7_rubbing_completed")
        g.learn_knowledge("number_0347")
        g.complete_event("t3_unlocked")
        g.complete_event("tutorial_interact_done")
        g.add_item("present_fragment")
        g.scene13_anchor_slots["present"] = "present_fragment"
        g.remove_item("present_fragment")
        self.assertFalse(g.add_item("present_fragment"))
        for page in DIARY_PAGES:
            self.assertFalse(g.add_item(page))
        before = (list(g.discovered_items), list(g.solved_puzzles), list(g.story_events))
        for trip in range(2):
            with self.subTest(trip=trip):
                g.enter_space("T3")
                g.enter_space("T0")
                self.assertFalse(g.source_available("t7_letter"))
                for obj, item in (("t0_bedside_drawer", "pencil"),):
                    f.open(obj)
                    f.acknowledge_rewards(item)
                    f.open(obj)
                    self.assertEqual(f.ui.result["status"], "puzzle_solved")
                    f.ui.close()
                    self.assertEqual(g.inventory.count(item), 1)
                f.open("t0_desk")
                f.click("t0_diary")
                f.acknowledge_rewards("t0_fixed_diary")
                self.assertFalse(g.has_item("present_fragment"))
                self.assertFalse(set(DIARY_PAGES) & set(g.inventory))
                self.assertEqual(search_object(g, "t0_pillow", f.objects)["status"], "empty")
                self.assertFalse(g.has_item("rubbing_paper"))
                g.enter_space("T7")
                f.open("t7_desk_drawer")
                f.acknowledge_rewards("rubbing_paper")
                f.open("t7_desk")
                f.click("t7_letter")
                f.click("ok")
                f.click("close")
                self.assertEqual(g.inventory.count("t7_letter"), 1)
                self.assertTrue(g.t7_letter_is_read() and g.t7_rubbing_is_complete())
                self.assertEqual((g.discovered_items, g.solved_puzzles, g.story_events), before)
                self.assertFalse(g.chapter2_time.ashed)
                f.dialogue.start.assert_not_called()

    def test_loose_pages(self):
        f, g = self.f, self.f.game
        g.solve_puzzle("t0_bedside_drawer")
        for item in (*DIARY_PAGES, "pencil"):
            g.add_item(item)
        g.enter_space("T3")
        f.puzzle.discard_diary_drag()
        self.assertFalse(g.inventory)
        g.enter_space("T0")
        for obj in ("t0_pillow", "t0_windowsill"):
            self.assertEqual(search_object(g, obj, f.objects)["status"], "item_found")
            self.assertEqual(search_object(g, obj, f.objects)["status"], "empty")
        f.open("t0_bedside_drawer")
        f.acknowledge_rewards("pencil", "t0_diary_page_4")
        self.assertCountEqual(g.inventory, [*DIARY_PAGES, "pencil"])
