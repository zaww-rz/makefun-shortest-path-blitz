"""Test runner for makefun-shortest-path-blitz main.py.

Runs main.py on a set of hand-built cases (example + edge cases) and on
random small graphs cross-checked against a Floyd-Warshall reference.
Usage: python3 tests/cases.py
Exit 0 only when every case passes.
"""

import random
import subprocess
import sys
from pathlib import Path

MAIN = Path(__file__).resolve().parent.parent / "main.py"

# (name, stdin_text, expected_stdout)
CASES = [
    (
        "example-1based",
        "4 4 3\n1 2 1\n2 3 2\n1 3 5\n3 4 1\n1 4\n1 3\n2 4\n",
        "4\n3\n3",
    ),
    (
        "example-0based",
        "4 4 3\n0 1 1\n1 2 2\n0 2 5\n2 3 1\n0 3\n0 2\n1 3\n",
        "4\n3\n3",
    ),
    ("unreachable",
     "3 1 2\n1 2 7\n1 3\n3 1\n",
     "-1\n-1"),
    ("same-node",
     "3 2 3\n1 2 4\n2 3 5\n1 1\n2 2\n3 3\n",
     "0\n0\n0"),
    ("zero-weight",
     "3 3 2\n1 2 0\n2 3 0\n1 3 9\n1 3\n3 1\n",
     "0\n-1"),
    ("multi-edge-min",
     "2 3 1\n1 2 10\n1 2 3\n1 2 7\n1 2\n",
     "3"),
    ("self-loop",
     "2 2 2\n1 1 5\n1 2 2\n1 2\n1 1\n",
     "2\n0"),
    ("single-node-no-edges",
     "1 0 2\n1 1\n1 1\n",
     "0\n0"),
    ("single-node-0based",
     "1 0 1\n0 0\n",
     "0"),
    ("no-queries",
     "2 1 0\n1 2 3\n",
     ""),
    ("disconnected-components",
     "6 2 3\n1 2 1\n4 5 2\n1 2\n4 5\n2 4\n",
     "1\n2\n-1"),
    ("zero-weight-cycle",
     "3 3 1\n1 2 0\n2 3 0\n3 1 0\n1 3\n",
     "0"),
    ("long-chain",
     "5 4 1\n1 2 1\n2 3 1\n3 4 1\n4 5 1\n1 5\n",
     "4"),
    ("shared-source-many-targets",
     "4 3 3\n1 2 2\n1 3 5\n1 4 1\n1 2\n1 3\n1 4\n",
     "2\n5\n1"),
    ("large-weights",
     "3 2 1\n1 2 1000000000\n2 3 1000000000\n1 3\n",
     "2000000000"),
    ("zero-based-unreachable-far",
     "5 2 2\n0 4 3\n4 2 1\n0 2\n3 0\n",
     "4\n-1"),
]


def run_main(stdin_text):
    proc = subprocess.run(
        [sys.executable, str(MAIN)],
        input=stdin_text.encode(),
        capture_output=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"main.py exited {proc.returncode}: {proc.stderr.decode()}")
    return proc.stdout.decode().strip()


def floyd_reference(n, edges, queries, one_based):
    inf = float("inf")
    d = [[inf] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for u, v, w in edges:
        if not one_based:
            pass
        a, b = (u - 1, v - 1) if one_based else (u, v)
        if 0 <= a < n and 0 <= b < n:
            d[a][b] = min(d[a][b], w)
    for k in range(n):
        dk = d[k]
        for i in range(n):
            dik = d[i][k]
            if dik == inf:
                continue
            di = d[i]
            for j in range(n):
                nd = dik + dk[j]
                if nd < di[j]:
                    di[j] = nd
    out = []
    for s, t in queries:
        a, b = (s - 1, t - 1) if one_based else (s, t)
        out.append(str(-1 if d[a][b] == inf else int(d[a][b])))
    return "\n".join(out)


def main():
    failures = 0
    for name, stdin_text, expected in CASES:
        got = run_main(stdin_text)
        ok = got == expected.strip()
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: got={got!r} expected={expected.strip()!r}")
        failures += 0 if ok else 1

    rng = random.Random(20261211)
    for trial in range(60):
        n = rng.randint(1, 9)
        one_based = rng.random() < 0.5
        lo = 1 if one_based else 0
        m = rng.randint(0, n * 3)
        edges = []
        for _ in range(m):
            edges.append((rng.randint(lo, lo + n - 1), rng.randint(lo, lo + n - 1),
                          rng.choice([0, 1, 2, 5, 9])))
        q = rng.randint(0, 8)
        queries = [(rng.randint(lo, lo + n - 1), rng.randint(lo, lo + n - 1))
                   for _ in range(q)]
        stdin_text = f"{n} {m} {q}\n"
        stdin_text += "".join(f"{u} {v} {w}\n" for u, v, w in edges)
        stdin_text += "".join(f"{s} {t}\n" for s, t in queries)
        expected = floyd_reference(n, edges, queries, one_based)
        got = run_main(stdin_text)
        ok = got == expected
        if not ok:
            failures += 1
            print(f"[FAIL] random trial {trial} (n={n}, one_based={one_based})")
            print("input:\n" + stdin_text)
            print(f"got={got!r} expected={expected!r}")
    print(f"random trials: 60 done, failures={failures}")
    print("ALL PASS" if failures == 0 else f"{failures} FAILURES")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
