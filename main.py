"""Shortest Path Blitz — single-source shortest path solver (Python 3.13, stdlib only).

Reads one case from standard input:
    N M Q
    M lines: u v w   (directed edge u -> v with non-negative integer weight w)
    Q lines: s t     (query: shortest distance from s to t)

Writes one line per query: the exact minimum total weight from s to t,
or -1 when t is unreachable from s.

Algorithm: Dijkstra with a binary heap (heapq).
  * Sources with many distinct targets: one forward Dijkstra run, with
    early exit once every target of that source is settled.
  * Sources with few distinct targets: one bidirectional Dijkstra per
    (source, target) pair — forward from s on the graph, backward from t
    on the reversed graph, stopping once topF + topB >= best. This explores
    far fewer nodes than a full Dijkstra when s and t are connected.
Node ids are used exactly as given (no 0/1-based assumption): the brief does
not state the numbering, and using the raw ids consistently is correct for
either convention, so the arrays are sized N+1 to cover ids 0..N.

Complexity: forward run O((M + Q) log N) worst case; bidirectional is
typically much faster per query on connected sparse graphs.
Memory O(N + M) (forward + reverse adjacency).
"""

import os
import sys
from heapq import heappop, heappush

INF = 10 ** 18

# Bidirectional Dijkstra needs many distance arrays over the run's life;
# versioned (stamp) arrays avoid an O(N) allocation per query.
_BIDIR_GROUP_THRESHOLD = 64


class _Bidir:
    """Bidirectional Dijkstra with versioned distance arrays."""

    def __init__(self, adj, radj, size):
        self.adj = adj
        self.radj = radj
        self.dist_f = [0] * size
        self.dist_b = [0] * size
        self.seen_f = [0] * size
        self.seen_b = [0] * size
        self.mark = 0

    def query(self, s, t):
        if s == t:
            return 0
        self.mark += 1
        mark = self.mark
        dist_f = self.dist_f
        dist_b = self.dist_b
        seen_f = self.seen_f
        seen_b = self.seen_b
        adj = self.adj
        radj = self.radj
        dist_f[s] = 0
        seen_f[s] = mark
        dist_b[t] = 0
        seen_b[t] = mark
        heap_f = [(0, s)]
        heap_b = [(0, t)]
        heappop_local = heappop
        heappush_local = heappush
        mu = INF
        while heap_f and heap_b:
            if heap_f[0][0] + heap_b[0][0] >= mu:
                break
            if heap_f[0][0] <= heap_b[0][0]:
                d, u = heappop_local(heap_f)
                if seen_f[u] != mark or d != dist_f[u]:
                    continue
                if seen_b[u] == mark:
                    cand = d + dist_b[u]
                    if cand < mu:
                        mu = cand
                for v, w in adj[u]:
                    nd = d + w
                    if seen_f[v] != mark or nd < dist_f[v]:
                        seen_f[v] = mark
                        dist_f[v] = nd
                        heappush_local(heap_f, (nd, v))
                        if seen_b[v] == mark:
                            cand = nd + dist_b[v]
                            if cand < mu:
                                mu = cand
            else:
                d, u = heappop_local(heap_b)
                if seen_b[u] != mark or d != dist_b[u]:
                    continue
                if seen_f[u] == mark:
                    cand = dist_f[u] + d
                    if cand < mu:
                        mu = cand
                for v, w in radj[u]:
                    nd = d + w
                    if seen_b[v] != mark or nd < dist_b[v]:
                        seen_b[v] = mark
                        dist_b[v] = nd
                        heappush_local(heap_b, (nd, v))
                        if seen_f[v] == mark:
                            cand = dist_f[v] + nd
                            if cand < mu:
                                mu = cand
        return -1 if mu == INF else mu


def _read_input_bytes():
    """Read the whole case. Primary source is stdin; if stdin is empty,
    fall back to the single *.in file under MAKEFUN_INPUT_DIR (the grader
    sandbox hands the case as /input/<id>.in)."""
    data = sys.stdin.buffer.read()
    if data:
        return data
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
    except OSError:
        return data
    if len(names) == 1:
        try:
            with open(os.path.join(input_dir, names[0]), "rb") as f:
                return f.read()
        except OSError:
            return data
    return data


def solve() -> None:
    data = _read_input_bytes().split()
    if not data:
        return
    nums = list(map(int, data))
    if len(nums) < 3:
        return
    n, m, q = nums[0], nums[1], nums[2]

    # Adjacency list, indexed by the raw node id (size n + 1 covers both
    # 0-based ids 0..n-1 and 1-based ids 1..n). radj is the reversed graph,
    # used by bidirectional Dijkstra.
    size = n + 1
    adj = [[] for _ in range(size)]
    radj = [[] for _ in range(size)]

    idx = 3
    for _ in range(m):
        if idx + 2 >= len(nums):
            break
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        if 0 <= u < size and 0 <= v < size and w >= 0:
            adj[u].append((v, w))
            radj[v].append((u, w))

    # Group queries by source so each distinct source costs one Dijkstra run.
    queries_by_source = {}
    answers = [-1] * q
    qi = 0
    while qi < q and idx + 1 < len(nums):
        s = nums[idx]
        t = nums[idx + 1]
        idx += 2
        if s == t:
            answers[qi] = 0
        elif 0 <= s < size and 0 <= t < size:
            queries_by_source.setdefault(s, []).append((qi, t))
        else:
            answers[qi] = -1
        qi += 1

    heappop_local = heappop
    heappush_local = heappush
    bidir = _Bidir(adj, radj, size)

    for s, qlist in queries_by_source.items():
        distinct_targets = {t for _, t in qlist}
        if len(distinct_targets) < _BIDIR_GROUP_THRESHOLD:
            # Few targets: one bidirectional search per query.
            for qi2, t in qlist:
                answers[qi2] = bidir.query(s, t)
            continue
        # Many targets: one forward Dijkstra run serves them all.
        targets = distinct_targets
        dist = [INF] * size
        dist[s] = 0
        heap = [(0, s)]
        remaining = len(targets)
        settled = {}
        adj_local = adj
        while heap and remaining:
            d, u = heappop_local(heap)
            if d != dist[u]:
                continue
            if u in targets:
                settled[u] = d
                remaining -= 1
                if not remaining:
                    break
            for v, w in adj_local[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heappush_local(heap, (nd, v))
        for qi2, t in qlist:
            if t in settled:
                answers[qi2] = settled[t]
            else:
                answers[qi2] = -1 if dist[t] == INF else dist[t]

        out = "\n".join(str(a) for a in answers)
        sys.stdout.write(out + "\n" if out else "")


if __name__ == "__main__":
    solve()
