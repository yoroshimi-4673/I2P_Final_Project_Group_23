import unittest

from mechanisms.chapter4.echo_branch import EchoBranch, Progress


class EchoBranchTests(unittest.TestCase):
    def test_causal_chain_and_dials(self):
        branch = EchoBranch()
        self.assertEqual(branch.stage, "E2")
        self.assertFalse(branch.operate("E2_NOW", "e2_paper", "operate"))
        for shape in ("circle", "square"):
            self.assertFalse(branch.operate("E2_PAST", "e2_frame", shape))
        self.assertEqual(branch.progress, 0)
        self.assertTrue(branch.operate("E2_PAST", "e2_frame", "triangle"))
        self.assertFalse(branch.operate("E2_PAST", "e2_frame", "triangle"))
        self.assertFalse(branch.operate("E2_FUTURE", "e2_page", "operate"))
        self.assertTrue(branch.operate("E2_NOW", "e2_paper", "operate"))
        self.assertTrue(branch.operate("E2_FUTURE", "e2_page", "operate"))
        self.assertFalse(branch.operate("E2_HALL", "e2_anchor", "submit"))
        self.assertTrue(branch.turn_dial("E2_HALL", "e2_anchor", 0, -1))
        self.assertEqual(branch.anchor_code, "9000")
        branch.turn_dial("E2_HALL", "e2_anchor", 0, 1)
        for index, digit in enumerate("0346"):
            for _ in range(int(digit)):
                branch.turn_dial("E2_HALL", "e2_anchor", index, 1)
        self.assertTrue(branch.operate("E2_HALL", "e2_anchor", "submit"))
        self.assertFalse(branch.contains("E2_HALL", "e2_anchor"))
        self.assertFalse(branch.operate("E3_WARD", "e3_monitor", "finish_recording"))
        self.assertTrue(branch.operate("E3_MACHINE", "e3_valve", "operate"))
        self.assertFalse(branch.operate("E3_MACHINE", "e3_valve", "operate"))
        self.assertFalse(branch.can_operate("E3_HALL", "e3_gate"))
        self.assertTrue(branch.operate("E3_WARD", "e3_monitor", "finish_recording"))
        self.assertFalse(branch.operate("E3_HALL", "e3_gate", "submit"))
        branch.turn_dial("E3_HALL", "e3_gate", 0, -1)
        for _ in range(3):
            branch.turn_dial("E3_HALL", "e3_gate", 1, -1)
        self.assertTrue(branch.operate("E3_HALL", "e3_gate", "submit"))
        self.assertFalse(branch.contains("E3_HALL", "e3_gate"))
        self.assertFalse(branch.operate("E4_LAB", "e4_chute", "operate"))
        self.assertTrue(branch.operate("E4_LAB", "e4_clock", "operate"))
        self.assertFalse(branch.operate("E4_LAB", "e4_home", "operate"))
        self.assertTrue(branch.operate("E4_LAB", "e4_chute", "operate"))
        self.assertTrue(branch.operate("E4_LAB", "e4_home", "operate"))
        self.assertEqual(branch.stage, "returning")
        self.assertFalse(branch.completed)
        self.assertTrue(branch.finish_return())
        self.assertFalse(branch.finish_return())
        self.assertEqual(EchoBranch.from_dict(branch.to_dict()), branch)

    def test_rejects_contradictory_state(self):
        for change in ({"progress": 12}, {"progress": True}, {"progress": int(Progress.ANCHOR)},
                       {"anchor_code": "1234"}, {"gate_code": "97"}, {"anchor_code": 346}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                EchoBranch.from_dict(EchoBranch().to_dict() | change)

    def test_anchor_draft_validation_and_legacy_dial_migration(self):
        # 舊版撥輪讀數須完整移入草稿
        legacy = {"progress": Progress.READING.value, "anchor_code": "0123", "gate_code": "00"}
        branch = EchoBranch.from_dict(legacy)
        self.assertEqual((branch.anchor_code, branch.anchor_draft), ("0123", "0123"))
        self.assertTrue(branch.set_anchor_draft("E2_HALL", ""))
        self.assertEqual(EchoBranch.from_dict(branch.to_dict()).anchor_draft, "")
        for draft in ("０", "12345", 34, None):
            with self.subTest(draft=draft), self.assertRaises(ValueError):
                EchoBranch.from_dict(legacy | {"anchor_draft": draft})
