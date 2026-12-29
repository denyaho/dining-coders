"""Liveness / burnout precision tests.

usage: python3 tests/liveness.py [path/to/codexion] [A|B|C ...]
A: burnout is logged within 10 ms   B: nothing is logged after a burnout
C: feasible parameters never burn out under edf
"""
import os
import pty
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

LIMIT_MS = 10
EPS = 2  # log stamps are taken slightly after the internal ones


def period(n, c, d, r, cd):
    """Period of a simple valid schedule: 2 groups (even n) or 3 (odd n)."""
    return max((2 if n % 2 == 0 else 3) * (c + cd), c + d + r)


def run(binary, args, timeout=90):
    out = subprocess.run([binary, *map(str, args)], timeout=timeout,
                         capture_output=True, text=True)
    return out.returncode, out.stdout.splitlines()


def repeat(binary, args, reps):
    workers = 1 if args[0] >= 50 else 4  # do not overload the machine
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(lambda _: run(binary, args), range(reps)))


def analyse(args, lines):
    """Return dict: burned, late, after (lines after burnout), errors."""
    n, limit, c, _, _, required, cd, _ = args
    start = [0] * n
    before = [0] * n
    count = [0] * n
    res = {"burned": None, "late": None, "after": 0, "errors": []}
    now = 0
    for line in lines:
        stamp, who, action = line.split(" ", 2)
        now, i = int(stamp), int(who) - 1
        if res["burned"] is not None:
            res["after"] += 1
            continue
        if "burned out" in action:
            res["burned"] = i + 1
            # A compile logged on the deadline itself does not reset it.
            base = before[i] if now - start[i] <= EPS else start[i]
            res["late"] = now - (base + limit)
        elif action == "is compiling":
            if now - start[i] > limit + LIMIT_MS:
                res["errors"].append(f"missed burnout: {line}")
            for j in {(i - 1) % n, (i + 1) % n} - {i}:
                if count[j] and now < start[j] + c + cd - EPS:
                    res["errors"].append(f"dongle/cooldown violated: {line}")
            before[i], start[i] = start[i], now
            count[i] += 1
    if res["burned"] is None and min(count) < required:
        res["errors"].append(f"stopped early: {count}")
    for i in range(n):
        if now - start[i] > limit + LIMIT_MS:
            res["errors"].append(f"coder {i + 1} overdue at the end")
    return res


def suite_a(binary):
    cases = [
        ("single coder", [1, 100, 50, 50, 50, 3, 0], 30),
        ("very short limit", [2, 5, 100, 10, 10, 3, 0], 30),
        ("burnout while compiling", [2, 100, 300, 10, 10, 3, 0], 30),
        ("burnout while debugging", [2, 150, 50, 400, 10, 5, 0], 30),
        ("burnout while refactoring", [2, 150, 50, 10, 400, 5, 0], 30),
        ("burnout waiting for dongle", [4, 310, 200, 100, 100, 5, 0], 20),
        ("burnout during cooldown", [2, 200, 50, 10, 10, 5, 500], 20),
        ("odd, infeasible", [5, 200, 100, 50, 50, 9, 0], 20),
        ("100 coders", [100, 150, 100, 50, 50, 9, 0], 20),
        ("200 coders", [200, 150, 100, 50, 50, 9, 0], 20),
    ]
    ok = True
    for name, base, reps in cases:
        for policy in ("fifo", "edf"):
            args = base + [policy]
            late, errors = [], []
            for code, lines in repeat(binary, args, reps):
                res = analyse(args, lines)
                errors += res["errors"]
                if code or res["burned"] is None:
                    errors.append(f"no burnout, exit={code}")
                else:
                    late.append(res["late"])
            good = not errors and late and max(late) <= LIMIT_MS \
                and min(late) >= -EPS
            ok &= bool(good)
            print(f"{'PASS' if good else 'FAIL'} A {name:28} {policy:4} "
                  f"late min/max={min(late, default=None)}/"
                  f"{max(late, default=None)}ms n={len(late)} {errors[:2]}")
    # Real arrival time on a terminal, not only the printed stamp.
    delay = []
    for _ in range(20):
        master, slave = pty.openpty()
        proc = subprocess.Popen([binary, "4", "310", "200", "100", "100", "5",
                                 "0", "edf"], stdout=slave)
        os.close(slave)
        text = os.read(master, 4096)
        t0 = time.time()  # first line = start of the simulation
        while b"burned out" not in text:
            text += os.read(master, 4096)
        arrival = (time.time() - t0) * 1000
        proc.wait()
        os.close(master)
        delay.append(arrival - 310)
    good = max(delay) <= LIMIT_MS
    ok &= good
    print(f"{'PASS' if good else 'FAIL'} A terminal arrival after the "
          f"deadline max={max(delay):.1f}ms")
    return ok


def suite_b(binary):
    # Phase changes land on the same millisecond as the burnout.
    cases = [
        ("compile end = burnout", [2, 100, 101, 50, 50, 9, 0], 200),
        ("many phase changes", [50, 100, 101, 50, 50, 9, 0], 200),
        ("200 coders", [200, 100, 101, 50, 50, 9, 0], 100),
    ]
    ok = True
    for name, base, reps in cases:
        for policy in ("fifo", "edf"):
            args = base + [policy]
            bad = sum(analyse(args, lines)["after"] > 0
                      for _, lines in repeat(binary, args, reps))
            ok &= bad == 0
            print(f"{'PASS' if not bad else 'FAIL'} B {name:28} {policy:4} "
                  f"runs with a log after burnout: {bad}/{reps}")
    return ok


def suite_c(binary):
    shapes = [("no cooldown", 60, 30, 30, 0), ("cooldown", 40, 20, 20, 30),
              ("long think", 40, 100, 100, 0), ("zero think", 60, 0, 0, 0)]
    jobs = []
    for n in (2, 3, 4, 5, 7, 20, 51, 100, 199):
        for name, c, d, r, cd in shapes:
            for margin in (1.1, 1.25, 1.5):
                limit = int(period(n, c, d, r, cd) * margin)
                jobs.append((name, margin, [n, limit, c, d, r, 10, cd, "edf"]))

    def one(job):
        code, lines = run(binary, job[2])
        return code, analyse(job[2], lines)

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(one, jobs))
    ok, passed = True, 0
    for job, (code, res) in zip(jobs, results):
        runs = [(code, res)]
        if code or res["burned"] or res["errors"]:
            runs = [one(job) for _ in range(5)]  # confirm alone, no parallelism
        bad = [r for r in runs if r[0] or r[1]["burned"] or r[1]["errors"]]
        if not bad:
            passed += 1
            continue
        ok = False
        print(f"FAIL C {job[0]:12} margin={job[1]} {job[2]} "
              f"{len(bad)}/{len(runs)} e.g. burned={bad[0][1]['burned']} "
              f"{bad[0][1]['errors'][:1]}")
    print(f"C: {passed}/{len(jobs)} parameter sets pass")
    return ok


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "./codexion"
    wanted = [a.upper() for a in sys.argv[2:]] or ["A", "B", "C"]
    suites = {"A": suite_a, "B": suite_b, "C": suite_c}
    sys.exit(0 if all([suites[w](path) for w in wanted]) else 1)
