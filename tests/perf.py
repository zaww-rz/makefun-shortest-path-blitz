"""Performance test for makefun-shortest-path-blitz main.py.

Generates large sparse directed graphs and times main.py end to end.
Variants:
  A: N=100000, M=300000, Q=1000 with 1000 distinct sources (worst case:
     one Dijkstra run per query).
  B: N=100000, M=300000, Q=1000 with 10 distinct sources (grouped case).
  C: N=200000, M=600000, Q=2000 with 2000 distinct sources (bigger).
Usage: python3 tests/perf.py
"""

import random
import subprocess
import sys
import time
from pathlib import Path

MAIN = Path(__file__).resolve().parent.parent / "main.py"


def gen(n, m, q, n_sources, seed):
    rng = random.Random(seed)
    lines = [f"{n} {m} {q}"]
    for _ in range(m):
        u = rng.randint(1, n)
        v = rng.randint(1, n)
        w = rng.randint(0, 1000)
        lines.append(f"{u} {v} {w}")
    sources = rng.sample(range(1, n + 1), min(n_sources, n))
    for i in range(q):
        s = sources[i % len(sources)]
        t = rng.randint(1, n)
        lines.append(f"{s} {t}")
    return ("\n".join(lines) + "\n").encode()


def time_run(data, label):
    start = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(MAIN)],
        input=data, capture_output=True, timeout=600,
    )
    elapsed = time.perf_counter() - start
    assert proc.returncode == 0, proc.stderr.decode()[:2000]
    lines = proc.stdout.decode().strip().split("\n")
    print(f"{label}: {elapsed:.3f}s wall (incl. interpreter start), "
          f"{len(lines)} answers, first={lines[:3]}")
    return elapsed


def main():
    print("Python:", sys.version.split()[0])
    data_a = gen(100_000, 300_000, 1_000, 1_000, 1)
    print(f"input A: {len(data_a) / 1e6:.1f} MB")
    time_run(data_a, "A N=100k M=300k Q=1000 distinct-sources=1000")
    data_b = gen(100_000, 300_000, 1_000, 10, 2)
    time_run(data_b, "B N=100k M=300k Q=1000 distinct-sources=10")
    data_c = gen(200_000, 600_000, 2_000, 2_000, 3)
    print(f"input C: {len(data_c) / 1e6:.1f} MB", flush=True)
    time_run(data_c, "C N=200k M=600k Q=2000 distinct-sources=2000")
    data_d = gen(100_000, 300_000, 5_000, 1, 4)
    time_run(data_d, "D N=100k M=300k Q=5000 distinct-sources=1")


if __name__ == "__main__":
    main()
