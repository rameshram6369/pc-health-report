import unittest
import pchealth as p


class Tests(unittest.TestCase):
    def test_judge_levels(self):
        self.assertEqual(p.judge(50, "disk"), "OK")
        self.assertEqual(p.judge(85, "disk"), "WARN")
        self.assertEqual(p.judge(95, "disk"), "FAIL")

    def test_battery_charging_is_ok(self):
        self.assertEqual(p.judge_battery(5, True), "OK")
        self.assertEqual(p.judge_battery(10, False), "FAIL")
        self.assertEqual(p.judge_battery(25, False), "WARN")

    def test_verdict_worst_wins(self):
        ok = ("cpu", "CPU", "OK", "")
        self.assertEqual(p.verdict([ok, ok]), "HEALTHY")
        self.assertEqual(p.verdict([ok, ("ram", "RAM", "WARN", "")]), "WARNING")
        self.assertEqual(p.verdict([("ram", "RAM", "WARN", ""), ("disk", "D", "FAIL", "")]), "PROBLEM")

    def test_skip_does_not_cause_problem(self):
        self.assertEqual(p.verdict([("temp", "T", "SKIP", "")]), "HEALTHY")

    def test_every_check_has_advice(self):
        for key in ("cpu", "ram", "disk", "battery", "temp"):
            self.assertIn(key, p.ADVICE)


if __name__ == "__main__":
    unittest.main()
