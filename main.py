#!/usr/bin/env python3
"""Futoshiki Blitz solver.

Reads a batch of Futoshiki puzzles and writes the unique solution of each.

Grading contract: the batch is the only ``.in`` file in ``/input`` and the
answers go to ``/output/<id>.out``.  When no such file exists (running by
hand) the batch is read from standard input and answers go to standard
output, so the brief's sample command works too.

Method
------
Every cell carries a bitmask domain (bit ``v`` set means value ``v`` is
still possible).  A work queue propagates three kinds of consequence
until a fixed point, then the search branches on the most constrained
cell (minimum remaining values):

* a singleton cell removes its value from every row/column peer;
* an inequality ``a < b`` carries bounds through empty cells: ``b``
  keeps only values above ``min(a)`` and ``a`` keeps only values below
  ``max(b)`` -- chaining these through the queue gives every cell the
  bound implied by the longest inequality chain through it;
* hidden singles: if a value fits in exactly one cell of a row or
  column, that cell is forced to it; naked pairs (two cells of a unit
  sharing the same two-value domain) strip those values from the
  unit's other open cells.

Domains are copied (a short list of small ints) at each branch, so
backtracking needs no undo trail.
"""

import os
import sys

# LT[v] = mask of values < v, GT[v] = mask of values > v (values 1..8).
LT = [0, 0, 0b10, 0b110, 0b1110, 0b11110, 0b111110, 0b1111110, 0b11111110]
GT = [0, 0b111111100, 0b111111000, 0b111110000, 0b111100000,
      0b111000000, 0b110000000, 0b100000000, 0]

# Per-size geometry, built once and shared by every puzzle of that size:
# (peer tuple per cell, row+column units).
_GEOMETRY = {}


def geometry(n):
    got = _GEOMETRY.get(n)
    if got is not None:
        return got
    peers = []
    for r in range(n):
        for c in range(n):
            ps = [r * n + cc for cc in range(n) if cc != c]
            ps += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(ps))
    units = [tuple(r * n + c for c in range(n)) for r in range(n)]
    units += [tuple(r * n + c for r in range(n)) for c in range(n)]
    got = (peers, units)
    _GEOMETRY[n] = got
    return got


class Puzzle:
    """One Futoshiki puzzle: geometry plus its inequality graph."""

    __slots__ = ("n", "peers", "units", "less", "greater", "degree")

    def __init__(self, n, edges):
        self.n = n
        self.peers, self.units = geometry(n)
        less = [[] for _ in range(n * n)]     # less[i]: cells that must be < i
        greater = [[] for _ in range(n * n)]  # greater[i]: cells that must be > i
        seen = set()
        for a, b in edges:                    # a < b
            if (a, b) in seen or a == b:
                continue
            seen.add((a, b))
            greater[a].append(b)
            less[b].append(a)
        self.less = less
        self.greater = greater
        self.degree = [len(less[i]) + len(greater[i]) for i in range(n * n)]


def propagate(puz, dom, queue):
    """Drive domains to a fixed point; return False on contradiction.

    ``queue`` holds cells whose domain just shrank (initially: the givens
    and every inequality endpoint, so chain bounds get started).
    """
    peers = puz.peers
    less = puz.less
    greater = puz.greater
    units = puz.units
    n = puz.n
    in_queue = bytearray(n * n)
    stack = []
    for cell in queue:
        if not in_queue[cell]:
            in_queue[cell] = 1
            stack.append(cell)

    while True:
        while stack:
            cell = stack.pop()
            in_queue[cell] = 0
            d = dom[cell]
            if d == 0:
                return False
            if d & (d - 1) == 0:
                # Singleton: peers lose this value.
                keep = ~d
                for p in peers[cell]:
                    pd = dom[p]
                    if pd & d:
                        nd = pd & keep
                        if nd == 0:
                            return False
                        dom[p] = nd
                        if not in_queue[p]:
                            in_queue[p] = 1
                            stack.append(p)
            # Inequality bounds through this cell, in both directions.
            lo = (d & -d).bit_length() - 1   # smallest possible value
            hi = d.bit_length() - 1          # largest possible value
            above = GT[lo]
            for b in greater[cell]:      # cell < b  =>  b > min(cell)
                bd = dom[b]
                nd = bd & above
                if nd != bd:
                    if nd == 0:
                        return False
                    dom[b] = nd
                    if not in_queue[b]:
                        in_queue[b] = 1
                        stack.append(b)
            below = LT[hi]
            for a in less[cell]:         # a < cell  =>  a < max(cell)
                ad = dom[a]
                nd = ad & below
                if nd != ad:
                    if nd == 0:
                        return False
                    dom[a] = nd
                    if not in_queue[a]:
                        in_queue[a] = 1
                        stack.append(a)

        # Hidden singles and naked pairs over rows and columns.  Collect
        # every forced assignment first, apply them together, then
        # re-propagate.  Naked pairs (two cells of a unit sharing the
        # same two-value domain) strip those values from the unit's
        # other open cells; they are only applied when no hidden single
        # fired, since a forced assignment may dissolve the pair.
        forced = None
        pair_cuts = None
        for unit in units:
            counts = [0] * (n + 1)
            last = [-1] * (n + 1)
            open_cells = 0
            pairs = {}
            for cell in unit:
                d = dom[cell]
                if d & (d - 1) == 0:
                    counts[d.bit_length() - 1] = 99  # already placed here
                else:
                    open_cells += 1
                    if d.bit_count() == 2:
                        pairs[d] = pairs.get(d, 0) + 1
                    while d:
                        bit = d & -d
                        v = bit.bit_length() - 1
                        counts[v] += 1
                        last[v] = cell
                        d ^= bit
            if not open_cells:
                continue
            for v in range(1, n + 1):
                c = counts[v]
                if c == 0:
                    return False
                if c == 1:
                    if forced is None:
                        forced = []
                    forced.append((last[v], 1 << v))
            for mask, how_many in pairs.items():
                if how_many > 2:
                    return False
                if how_many == 2:
                    for cell in unit:
                        d = dom[cell]
                        if d != mask and d & mask and d & (d - 1):
                            if pair_cuts is None:
                                pair_cuts = []
                            pair_cuts.append((cell, mask))
        if not forced:
            if not pair_cuts:
                return True
            for cell, mask in pair_cuts:
                nd = dom[cell] & ~mask
                if nd == 0:
                    return False
                if nd != dom[cell]:
                    dom[cell] = nd
                    if not in_queue[cell]:
                        in_queue[cell] = 1
                        stack.append(cell)
            if not stack:
                return True
            continue
        for cell, bit in forced:
            d = dom[cell]
            if d == bit:
                continue
            if not d & bit:
                return False
            dom[cell] = bit
            if not in_queue[cell]:
                in_queue[cell] = 1
                stack.append(cell)
        if not stack:
            return True


def search(puz, dom):
    """Branch on the most constrained open cell; dom is already propagated."""
    best = -1
    best_size = 99
    best_degree = -1
    degree = puz.degree
    for cell, d in enumerate(dom):
        size = d.bit_count()
        if size > 1 and (size < best_size or
                         (size == best_size and degree[cell] > best_degree)):
            best = cell
            best_size = size
            best_degree = degree[cell]
            if size == 2 and best_degree >= 4:
                break
    if best < 0:
        return dom
    d = dom[best]
    while d:
        bit = d & -d
        d ^= bit
        child = dom[:]
        child[best] = bit
        if propagate(puz, child, (best,)):
            solved = search(puz, child)
            if solved is not None:
                return solved
    return None


def solve_batch(data):
    """Solve every puzzle in the batch bytes; return the output text."""
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 0
    total = nums[pos]
    pos += 1
    out_lines = []
    append = out_lines.append
    for _ in range(total):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        full = (1 << (n + 1)) - 2  # bits 1..n
        dom = [full] * m
        seeds = []
        for cell in range(m):
            v = nums[pos]
            pos += 1
            if v:
                dom[cell] = 1 << v
                seeds.append(cell)
        edges = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            a = r1 * n + c1
            b = r2 * n + c2
            edges.append((a, b))
            seeds.append(a)
            seeds.append(b)
        puz = Puzzle(n, edges)
        if not propagate(puz, dom, seeds):
            raise ValueError("puzzle has no solution")
        solved = search(puz, dom)
        if solved is None:
            raise ValueError("puzzle has no solution")
        for r in range(n):
            base = r * n
            append(" ".join(str(solved[base + c].bit_length() - 1)
                            for c in range(n)))
    return "\n".join(out_lines) + "\n"


def main():
    inputs = []
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    for name in sorted(names):
        if name.endswith(".in"):
            inputs.append(name)
    if inputs:
        os.makedirs("/output", exist_ok=True)
        for name in inputs:
            with open("/input/" + name, "rb") as fh:
                answer = solve_batch(fh.read())
            with open("/output/" + name[:-3] + ".out", "w") as fh:
                fh.write(answer)
    else:
        data = sys.stdin.buffer.read()
        if data.split():
            sys.stdout.write(solve_batch(data))


if __name__ == "__main__":
    main()
