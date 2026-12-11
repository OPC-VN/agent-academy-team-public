import math
import unittest
from datetime import date

from . import helpers  # noqa: F401  (chèn sys.path)
import flashcards


class ScheduleTest(unittest.TestCase):
    def test_first_review_grade5(self):
        ef, interval, reps, nxt = flashcards.schedule(2.5, 0, 0, 5, date(2026, 12, 31))
        self.assertAlmostEqual(ef, 2.6)
        self.assertEqual((interval, reps, nxt), (1, 1, date(2027, 1, 1)))

    def test_second_review_grade4_interval_6(self):
        ef, interval, reps, nxt = flashcards.schedule(2.6, 1, 1, 4, date(2027, 1, 1))
        self.assertAlmostEqual(ef, 2.6)
        self.assertEqual((interval, reps, nxt), (6, 2, date(2027, 1, 7)))

    def test_third_review_ceil(self):
        ef, interval, reps, nxt = flashcards.schedule(2.6, 6, 2, 5, date(2027, 1, 1))
        self.assertAlmostEqual(ef, 2.7)
        self.assertEqual(interval, math.ceil(6 * 2.7))
        self.assertEqual(interval, 17)
        self.assertEqual(reps, 3)
        self.assertEqual(nxt, date(2027, 1, 18))

    def test_fail_resets_and_lowers_ef(self):
        ef, interval, reps, nxt = flashcards.schedule(2.5, 17, 3, 2, date(2026, 12, 4))
        self.assertAlmostEqual(ef, 2.18)
        self.assertEqual((interval, reps, nxt), (1, 0, date(2026, 12, 5)))

    def test_ef_floor(self):
        ef, interval, reps = 2.5, 0, 0
        for _ in range(10):
            ef, interval, reps, _d = flashcards.schedule(ef, interval, reps, 0, date(2026, 12, 4))
        self.assertGreaterEqual(ef, 1.3)
        self.assertAlmostEqual(ef, 1.3)

    def test_grade_out_of_range(self):
        for bad in (6, -1):
            with self.assertRaises(ValueError):
                flashcards.schedule(2.5, 0, 0, bad, date(2026, 12, 4))


if __name__ == "__main__":
    unittest.main()
