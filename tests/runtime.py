"""Run the actual executable from the project root."""
import subprocess
import unittest

TAKE = "has taken a dongle"
COMPILE = "is compiling"
BURN = "has burned out"
CYCLE = [TAKE, TAKE, COMPILE, "is debugging", "is refactoring"]


class Runtime(unittest.TestCase):
    def run_case(self, args, expected=0):
        result = subprocess.run(["./codexion", *map(str, args)], timeout=5,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        return result

    def test_invalid_arguments(self):
        valid = [2, 800, 20, 10, 10, 2, 0, "fifo"]
        for args in (valid[:-1], valid + [1], valid[:-1] + ["random"],
                     *([bad] + valid[1:] for bad in ("", "-1", "2x", "9"*30))):
            with self.subTest(args=args):
                result = self.run_case(args, 1)
                self.assertTrue(result.stderr)
                self.assertFalse(result.stdout)

    def check_log(self, args, burnout):
        n, limit, duration, _, _, required, cooldown, _ = args
        events = self.run_case(args).stdout.splitlines()
        self.assertTrue(events)
        counts = [0] * n
        starts = [0] * n
        ready = [0] * n
        phases = [0] * n
        previous = 0
        burned = False
        for line in events:
            stamp, coder, action = line.split(" ", 2)
            now, i = int(stamp), int(coder) - 1
            self.assertIn(i, range(n), line)
            self.assertGreaterEqual(now, previous, line)
            previous = now
            self.assertFalse(burned, line)
            if action == BURN:
                self.assertGreaterEqual(now - starts[i], limit - 1, line)
                burned = True
                continue
            self.assertEqual(action, CYCLE[phases[i]], line)
            phases[i] = (phases[i] + 1) % len(CYCLE)
            pair = (i, (i + 1) % n)
            if action == TAKE:
                self.assertGreaterEqual(now, max(ready[d] for d in pair), line)
            if action == COMPILE:
                counts[i] += 1
                starts[i] = now
                for d in pair:
                    self.assertGreaterEqual(now, ready[d], line)
                    ready[d] = now + duration + cooldown
        self.assertEqual(burned, burnout)
        if n == 1:
            self.assertEqual([e.split(" ", 2)[2] for e in events], [TAKE, BURN])
        if not burnout:
            self.assertGreaterEqual(min(counts), required, counts)

    def test_simulation(self):
        cases = [
            ("single", [1, 100, 20, 10, 10, 2, 0], True),
            ("burnout during compile", [2, 100, 300, 10, 10, 3, 0], True),
            ("even", [4, 1500, 30, 10, 10, 3, 0], False),
            ("odd", [5, 1500, 20, 10, 10, 3, 5], False),
            ("shared pair cooldown", [2, 1500, 20, 5, 5, 3, 60], False),
            ("contention", [20, 2000, 10, 5, 5, 5, 2], False),
        ]
        for policy in ("fifo", "edf"):
            for name, args, burnout in cases:
                with self.subTest(policy=policy, case=name):
                    self.check_log(args + [policy], burnout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
