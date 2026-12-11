"""Fuzz bidirectional Dijkstra against plain forward Dijkstra.

Builds random directed graphs (including disconnected components and
zero-weight edges), then compares _Bidir.query(s, t) with a reference
forward Dijkstra for many (s, t) pairs. Any mismatch is a correctness
bug in the bidirectional stop condition.
Usage: python3 tests/bidir_fuzz.py
"""

import random
import sys
from heapq import heappop, heappush
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import _Bidir  # noqa: E402

INF = 10 ** 18


def forward(adj, s, t, size):
    if s == t:
        return 0
    dist = [INF] * size
    dist[s] = 0
    heap = [(0, s)]
    while heap:
        d, u = heappop(heap)
        if d != dist[u]:
            continue
        if u == t:
            return d
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd, v))
    return -1 if dist[t] == INF else dist[t]


def main():
    rng = random.Random(777)
    total = 0
    for trial in range(40):
        n = rng.randint(5, 120)
        size = n + 1
        one_based = rng.random() < 0.5
        lo = 1 if one_based else 0
        # Random density: sometimes sparse, sometimes two disconnected halves.
        m = rng.randint(0, n * 4)
        adj = [[] for _ in range(size)]
        radj = [[] for _ in range(size)]
        for _ in range(m):
            u = rng.randint(lo, lo + n - 1)
            v = rng.randint(lo, lo + n - 1)
            if rng.random() < 0.3:
                # Force a split: edges only inside one half.
                half = rng.randint(0, 1)
                u = rng.randint(lo + half * (n // 2), lo + (half + 1) * (n // 2) - 1)
                v = rng.randint(lo + half * (n // 2), lo + (half + 1) * (n // 2) - 1)
            w = rng.choice([0, 0, 1, 2, 5, 17, 100])
            adj[u].append((v, w))
            radj[v].append((u, w))
        bidir = _Bidir(adj, radj, size)
        for _ in range(60):
            s = rng.randint(lo, lo + n - 1)
            t = rng.randint(lo, lo + n - 1)
            got = bidir.query(s, t)
            exp = forward(adj, s, t, size)
            total += 1
            if got != exp:
                print(f"MISMATCH trial={trial} n={n} s={s} t={t}: got={got} exp={exp}")
                return 1
    # Chain graphs: long thin paths stress the bidirectional stop condition
    # (the two searches meet in the middle of a long chain).
    for n in (50, 200):
        size = n + 1
        adj = [[] for _ in range(size)]
        radj = [[] for _ in range(size)]
        for i in range(1, n):
            w = rng.choice([0, 1, 3])
            adj[i].append((i + 1, w))
            radj[i + 1].append((i, w))
        bidir = _Bidir(adj, radj, size)
        for s in (1, 2, n // 2):
            for t in (n, n - 1, 1):
                got = bidir.query(s, t)
                exp = forward(adj, s, t, size)
                total += 1
                if got != exp:
                    print(f"MISMATCH chain n={n} s={s} t={t}: got={got} exp={exp}")
                    return 1
    print(f"bidir fuzz: {total} queries, 0 mismatches — ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
