import unittest

from mechanisms.chapter4.parkour_manager import PHYSICS, ParkourManager


def step(run, frames=1, **inputs):
    for _ in range(frames):
        if result := run.update(PHYSICS["step"], **inputs):
            return result
    return None


def walk_to(run, target, *, slide=False):
    for _ in range(800):
        if run.x >= target:
            return None
        if result := step(run, direction=1, slide=slide):
            return result
    raise AssertionError(f"Could not reach {target}")


def traverse(run):
    """以一般移動、跳躍、等待與滑行跨過當前區段。"""
    if run.section == 0:
        assert walk_to(run, 339) is None
        assert step(run, direction=1, jump=True) is None
        assert walk_to(run, 704) is None
        assert step(run, direction=1, jump=True) is None
    elif run.section == 1:
        assert walk_to(run, 382) is None
        assert step(run, 385) is None
        assert step(run, direction=1, jump=True) is None
        assert walk_to(run, 598) is None
        assert run.grounded
        assert step(run, direction=1, jump=True) is None
        assert walk_to(run, 810) is None
        assert walk_to(run, 1005, slide=True) is None
    else:
        assert walk_to(run, 350) is None
        assert step(run, 180) is None
        assert run.paper_state() == "flat"
        assert walk_to(run, 613) is None
        assert step(run, direction=1, jump=True) is None
    return walk_to(run, run.level["goal"] + 1)


class ParkourTests(unittest.TestCase):
    def test_full_three_segment_playthrough(self):
        run = ParkourManager()
        for section in range(3):
            self.assertEqual(run.section, section)
            self.assertEqual(traverse(run), "complete")
            self.assertEqual(run.completed, list(range(section + 1)))
            self.assertIsNone(step(run, 150, direction=1))
            self.assertEqual(run.failures, [0, 0, 0])
            self.assertEqual(run.next_section(), section < 2)
        self.assertTrue(run.finished)

    def test_walk_stop_jump_no_air_jump_gravity_and_dt(self):
        run = ParkourManager()
        start = run.x
        step(run, 10, direction=1)
        self.assertGreater(run.x, start)
        step(run, 10, direction=-1)
        self.assertAlmostEqual(run.x, start)
        step(run, 5)
        self.assertAlmostEqual(run.x, start)
        step(run, jump=True)
        self.assertLess(run.y, PHYSICS["ground"])
        old_vy = run.vy
        step(run, jump=True)
        self.assertGreater(run.vy, old_vy)
        step(run, 110)
        self.assertTrue(run.grounded)
        self.assertEqual(run.y, PHYSICS["ground"])

        other = ParkourManager()
        for _ in range(20):
            other.update(1 / 60, direction=1)
        run = ParkourManager()
        step(run, 40, direction=1)
        self.assertAlmostEqual(run.x, other.x)
        self.assertGreater(run.camera + PHYSICS["width"], run.x)
        x = run.x
        run.update(10, direction=1)
        self.assertLessEqual(run.x - x, PHYSICS["speed"] * PHYSICS["max_dt"] + 1e-6)
        self.assertEqual(run.y, PHYSICS["ground"])

    def test_lift_warning_has_no_collision_then_becomes_solid(self):
        run = ParkourManager()
        self.assertEqual([state for _, state in run.platforms()], ["solid", "hidden", "hidden"])
        run.time = .4
        rect, state = list(run.platforms())[1]
        self.assertEqual(state, "warning")
        self.assertGreater(rect.top, PHYSICS["ground"])
        run.x, run.y, run.vy = 500, 305, 200
        step(run)
        self.assertFalse(run.grounded)
        run.time = .7
        run.y, run.vy = 305, 200
        step(run)
        self.assertTrue(run.grounded)

    def test_fall_and_hazard_retry_keep_prior_checkpoint(self):
        run = ParkourManager.from_dict({
            "section": 1, "completed": [0], "failures": [0, 0, 0], "preview_seen": False,
        })
        run.time = .24
        self.assertEqual(run.cart_warning(), "門燈預警")
        self.assertIsNone(run.cart_rect())
        run.time = 1.8
        first = run.cart_rect().x
        run.time += .12
        self.assertLess(run.cart_rect().x, first)
        run.x = run.cart_rect().centerx
        self.assertEqual(step(run), "retry")
        self.assertEqual(run.completed, [0])
        self.assertEqual(run.failures, [0, 1, 0])
        self.assertEqual((run.x, run.vx, run.vy, run.time), (108, 0, 0, 0))
        run.x, run.y = 450, PHYSICS["height"] + PHYSICS["fall_margin"] - 1
        run.vy = 250
        self.assertEqual(step(run), "retry")
        self.assertEqual(run.failures[1], 2)

    def test_shutter_collision_and_head_clearance(self):
        values = {"section": 1, "completed": [0], "failures": [0, 0, 0], "preview_seen": False}
        run = ParkourManager.from_dict(values)
        run.x = 820
        self.assertEqual(walk_to(run, 900), "retry")
        run = ParkourManager.from_dict(values)
        run.x = 820
        ground = run.body().bottom
        self.assertIsNone(walk_to(run, 900, slide=True))
        self.assertEqual(run.body().bottom, ground)
        self.assertEqual(run.body().height, PHYSICS["slide_height"])
        step(run, 6)
        self.assertTrue(run.sliding)
        self.assertIsNone(walk_to(run, 1005, slide=True))
        step(run)
        self.assertFalse(run.sliding)
        self.assertEqual(run.body().height, PHYSICS["body_height"])

    def test_paper_collisions_and_third_failure_preview_only_once(self):
        run = ParkourManager.from_dict({
            "section": 2, "completed": [0, 1], "failures": [0, 0, 0], "preview_seen": False,
        })
        self.assertEqual(run.paper_state(), "closed")
        run.time = 1
        self.assertEqual(run.paper_state(), "moving")
        run.time = 3
        self.assertEqual(run.paper_state(), "flat")
        run.x, run.y, run.vy = 510, 305, 200
        step(run)
        self.assertTrue(run.grounded)
        run.time = 6.1
        self.assertEqual(step(run), "retry")
        for _ in range(2):
            run.x = 364
            self.assertEqual(step(run, direction=1), "retry")
        self.assertGreater(run.preview_remaining, 0)
        states = {run.paper_state()}
        while run.preview_remaining:
            step(run, direction=1)
            states.add(run.paper_state())
        self.assertEqual(states, {"closed", "moving", "flat"})
        self.assertEqual(run.x, 108)
        self.assertTrue(run.preview_seen)
        run.x = 364
        self.assertEqual(step(run, direction=1), "retry")
        self.assertEqual(run.preview_remaining, 0)
        self.assertEqual(run.completed, [0, 1])

    def test_platform_side_and_underside_collision(self):
        run = ParkourManager()
        run.time = 1
        run.x, run.y = 438.5, 318
        step(run, direction=1)
        self.assertEqual(run.body().right, 450)
        self.assertEqual(run.vx, 0)
        run.x, run.y, run.vy = 500, 370, -210
        step(run)
        self.assertAlmostEqual(run.body().top, PHYSICS["ground"] + PHYSICS["floor_depth"])
        self.assertEqual(run.vy, 0)
