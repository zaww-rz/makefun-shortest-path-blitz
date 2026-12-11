"""Focused benchmark for shortest-path main.py (small, quick, flushed output).

Steps:
  1. Time input parsing alone (read + split + map int).
  2. Time a single full Dijkstra from one source (in-process).
  3. Time main.py on Q=100 distinct sources, N=100k, M=300k.
  4. Time main.py on Q=1000 grouped into 10 sources, N=100k, M=300k.
Usage: python3 tests/bench_small.py
"""

import random
import subprocess
import sys
import time
from heapq import heappop, heappush
from pathlib import Path

MAIN = Path(__file__).resolve().parent.parent / "main.py"


def gen(n, m, q, n_sources, seed):
    rng = random.Random(seed)
    lines = [f"{n} {m} {q}"]
    for _ in range(m):
        lines.append(f"{rng.randint(1, n)} {rng.randint(1, n)} {rng.randint(0, 1000)}")
    sources = rng.sample(range(1, n + 1), min(n_sources, n))
    for i in range(q):
        lines.append(f"{sources[i % len(sources)]} {rng.randint(1, n)}")
    return ("\n".join(lines) + "\n").encode()


def main():
    n, m = 100_000, 300_000
    print("generating graph ...", flush=True)
    data = gen(n, m, 100, 100, 1)
    print(f"input: {len(data) / 1e6:.1f} MB", flush=True)

    t0 = time.perf_counter()
    nums = list(map(int, data.split()))
    t1 = time.perf_counter()
    print(f"parse only: {t1 - t0:.3f}s for {len(nums)} ints", flush=True)

    # Build adjacency like main.py does, then time one full Dijkstra.
    t0 = time.perf_counter()
    adj = [[] for _ in range(n + 1)]
    radj = [[] for _ in range(n + 1)]
    idx = 3
    for _ in range(m):
        u, v, w = nums[idx], nums[idx + 1], nums[idx + 2]
        idx += 3
        adj[u].append((v, w))
        radj[v].append((u, w))
    t1 = time.perf_counter()
    print(f"build forward+reverse adjacency: {t1 - t0:.3f}s", flush=True)
    INF = 10 ** 18
    t0 = time.perf_counter()
    dist = [INF] * (n + 1)
    dist[1] = 0
    heap = [(0, 1)]
    while heap:
        d, u = heappop(heap)
        if d != dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd, v))
    t1 = time.perf_counter()
    reached = sum(1 for x in dist if x != INF)
    print(f"one full Dijkstra from node 1: {t1 - t0:.3f}s, reached {reached}/{n} nodes",
          flush=True)

    for label, q, ns in [("Q=100 distinct sources", 100, 100),
                         ("Q=1000 / 10 sources", 1000, 10)]:
        d = gen(n, m, q, ns, 2)
        t0 = time.perf_counter()
        proc = subprocess.run([sys.executable, str(MAIN)], input=d,
                              capture_output=True, timeout=900)
        t1 = time.perf_counter()
        assert proc.returncode == 0, proc.stderr.decode()[:1000]
        nans = len(proc.stdout.decode().strip().split("\n"))
        print(f"main.py {label}: {t1 - t0:.3f}s, {nans} answers", flush=True)


if __name__ == "__main__":
    main()
