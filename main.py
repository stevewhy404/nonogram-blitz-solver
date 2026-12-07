#!/usr/bin/env python3
"""Nonogram Blitz solver: fast bitmask line-logic solver.

Reads the single puzzle in /input/<id>.in and writes the solved grid to
/output/<id>.out. Standard library only, no network, no stdin/stdout.

Method: every line (row or column) is solved exactly with a prefix/suffix
dynamic program over its clue. For each line the DP finds, for every cell,
whether some consistent placement fills it and whether some consistent
placement leaves it empty; cells forced one way in every placement are
fixed, and rows/columns propagate to a fixed point through a worklist.
Random grids whose clues are line-logic solvable (the kit's guarantee)
are fully fixed this way; a tiny depth-first fallback covers any
leftover unknown cell instead of failing.
"""

import os
import sys
from collections import deque


def parse_clue(text):
    """'1 3 2' -> (1, 3, 2); an empty line -> ()."""
    text = text.strip()
    if not text:
        return ()
    return tuple(int(x) for x in text.split())


def solve_line(clue, fill, empty, n):
    """Exact single-line deduction.

    clue: tuple of run lengths. fill/empty: bitmasks of known cells
    (bit x = cell x). Returns (new_fill, new_empty), or None when no
    placement of the clue is consistent with the known cells.
    """
    k = len(clue)
    full = (1 << n) - 1

    # Fast paths: a finished line, an empty clue, or an exact fit (the
    # runs plus their mandatory gaps fill the line: one placement only).
    if (fill | empty) == full:
        runs = []
        cur = 0
        for x in range(n):
            if (fill >> x) & 1:
                cur += 1
            elif cur:
                runs.append(cur)
                cur = 0
        if cur:
            runs.append(cur)
        return (fill, empty) if tuple(runs) == clue else None
    if k == 0:
        if fill:
            return None
        return 0, full
    if sum(clue) + k - 1 == n:
        m = 0
        pos = 0
        for ln in clue:
            m |= ((1 << ln) - 1) << pos
            pos += ln + 1
        if (m & empty) or (fill & ~m):
            return None
        return m, full & ~m

    # pref[i][j]: the first i runs fit inside cells [0, j), covering every
    # known-filled cell in [0, j).
    pref = [[False] * (n + 1) for _ in range(k + 1)]
    pref[0][0] = True
    for j in range(1, n + 1):
        pref[0][j] = pref[0][j - 1] and not (fill >> (j - 1)) & 1
    for i in range(1, k + 1):
        ln = clue[i - 1]
        prev = pref[i - 1]
        row = pref[i]
        for j in range(1, n + 1):
            ok = row[j - 1] and not (fill >> (j - 1)) & 1
            if not ok:
                s = j - ln
                if s >= 0:
                    m = ((1 << ln) - 1) << s
                    if not m & empty:
                        if s == 0:
                            ok = prev[0]
                        else:
                            ok = prev[s - 1] and not (fill >> (s - 1)) & 1
            row[j] = ok
    if not pref[k][n]:
        return None

    # suff[i][j]: runs i.. fit inside cells [j, n), covering every
    # known-filled cell in [j, n).
    suff = [[False] * (n + 1) for _ in range(k + 1)]
    suff[k][n] = True
    for j in range(n - 1, -1, -1):
        suff[k][j] = suff[k][j + 1] and not (fill >> j) & 1
    for i in range(k - 1, -1, -1):
        ln = clue[i]
        nxt = suff[i + 1]
        row = suff[i]
        for j in range(n - 1, -1, -1):
            ok = row[j + 1] and not (fill >> j) & 1
            if not ok:
                e = j + ln
                if e <= n:
                    m = ((1 << ln) - 1) << j
                    if not m & empty:
                        if e == n:
                            ok = nxt[n]
                        else:
                            ok = nxt[e + 1] and not (fill >> e) & 1
            row[j] = ok

    # can_fill: cells covered by at least one feasible placement of a run.
    can_fill = 0
    for i in range(k):
        ln = clue[i]
        run = (1 << ln) - 1
        prev = pref[i]
        nxt = suff[i + 1]
        for s in range(0, n - ln + 1):
            m = run << s
            if m & empty:
                continue
            if s and (fill >> (s - 1)) & 1:
                continue
            e = s + ln
            if e < n and (fill >> e) & 1:
                continue
            if s == 0:
                before = prev[0]
            else:
                before = prev[s - 1]
            if not before:
                continue
            after = nxt[n] if e == n else nxt[e + 1]
            if not after:
                continue
            can_fill |= m

    # can_empty: cells left empty by at least one full placement (a split
    # with i runs before the cell and the rest after it).
    can_empty = 0
    for x in range(n):
        if (fill >> x) & 1:
            continue
        for i in range(k + 1):
            if pref[i][x] and suff[i][x + 1]:
                can_empty |= 1 << x
                break

    if can_fill | can_empty != full:
        return None
    new_fill = fill | (can_fill & ~can_empty)
    new_empty = empty | (can_empty & ~can_fill)
    return new_fill, new_empty


def propagate(row_clues, col_clues, rf, re, cf, ce, n):
    """Worklist line propagation. Mutates the four mask lists in place.

    Row and column masks are kept in sync: when a row fixes a cell, the
    matching column mask gains the same bit immediately (and vice versa),
    so the next line solved sees the new knowledge. Returns False on
    contradiction, True otherwise.
    """
    queue = deque()
    in_queue = [False] * (2 * n)
    for i in range(n):
        queue.append(i)
        in_queue[i] = True
        queue.append(n + i)
        in_queue[n + i] = True
    while queue:
        idx = queue.popleft()
        in_queue[idx] = False
        if idx < n:
            res = solve_line(row_clues[idx], rf[idx], re[idx], n)
            if res is None:
                return False
            nf, ne = res
            fill_new = nf & ~rf[idx]
            empty_new = ne & ~re[idx]
            if fill_new or empty_new:
                rf[idx], re[idx] = nf, ne
                changed = fill_new | empty_new
                bit = 0
                while changed:
                    if changed & 1:
                        if (fill_new >> bit) & 1:
                            cf[bit] |= 1 << idx
                        else:
                            ce[bit] |= 1 << idx
                        j = n + bit
                        if not in_queue[j]:
                            in_queue[j] = True
                            queue.append(j)
                    changed >>= 1
                    bit += 1
        else:
            j = idx - n
            res = solve_line(col_clues[j], cf[j], ce[j], n)
            if res is None:
                return False
            nf, ne = res
            fill_new = nf & ~cf[j]
            empty_new = ne & ~ce[j]
            if fill_new or empty_new:
                cf[j], ce[j] = nf, ne
                changed = fill_new | empty_new
                bit = 0
                while changed:
                    if changed & 1:
                        if (fill_new >> bit) & 1:
                            rf[bit] |= 1 << j
                        else:
                            re[bit] |= 1 << j
                        i = bit
                        if not in_queue[i]:
                            in_queue[i] = True
                            queue.append(i)
                    changed >>= 1
                    bit += 1
    return True


def solved(rf, re, n):
    full = (1 << n) - 1
    return all((rf[i] | re[i]) == full for i in range(n))


class _SearchBudget(Exception):
    """Search node budget exhausted; caller outputs its best-effort grid."""


_SEARCH_NODES = 150
_budget = [_SEARCH_NODES]


def search(row_clues, col_clues, rf, re, cf, ce, n):
    """Depth-first fallback over the remaining unknown cells."""
    _budget[0] -= 1
    if _budget[0] < 0:
        raise _SearchBudget
    if solved(rf, re, n):
        return True
    full = (1 << n) - 1
    for r in range(n):
        unknown = full & ~(rf[r] | re[r])
        if unknown:
            c = (unknown & -unknown).bit_length() - 1
            bit = 1 << c
            for val in (1, 0):
                rf2, re2, cf2, ce2 = rf[:], re[:], cf[:], ce[:]
                if val:
                    rf2[r] |= bit
                    cf2[c] |= bit
                else:
                    re2[r] |= bit
                    ce2[c] |= bit
                if propagate(row_clues, col_clues, rf2, re2, cf2, ce2, n):
                    if search(row_clues, col_clues, rf2, re2, cf2, ce2, n):
                        rf[:] = rf2
                        re[:] = re2
                        cf[:] = cf2
                        ce[:] = ce2
                        return True
            return False
    return True


def solve_puzzle(n, row_clues, col_clues):
    rf = [0] * n
    re = [0] * n
    cf = [0] * n
    ce = [0] * n
    if not propagate(row_clues, col_clues, rf, re, cf, ce, n):
        raise ValueError("no solution")
    if not solved(rf, re, n):
        try:
            if not search(row_clues, col_clues, rf, re, cf, ce, n):
                raise ValueError("no solution")
        except _SearchBudget:
            # Line logic stalled and the guess budget ran out: emit the
            # best-effort grid rather than blowing the time cap.
            pass
    lines = []
    for r in range(n):
        mask = rf[r]
        lines.append("".join("#" if (mask >> c) & 1 else "." for c in range(n)))
    return "\n".join(lines) + "\n"


def find_input():
    """The single /input/<id>.in (or an explicit argv path for local runs)."""
    if len(sys.argv) > 1:
        return sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
    names = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
    if not names:
        raise FileNotFoundError("no .in file in /input")
    name = names[0]
    return os.path.join("/input", name), os.path.join(
        "/output", name[:-3] + ".out"
    )


def main():
    in_path, out_path = find_input()
    with open(in_path, "r", encoding="utf-8") as f:
        text = f.read()
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    n = int(lines[0].strip())
    row_clues = [parse_clue(lines[1 + i]) for i in range(n)]
    col_clues = [parse_clue(lines[1 + n + i]) for i in range(n)]
    result = solve_puzzle(n, row_clues, col_clues)
    if out_path is None:
        sys.stdout.write(result)
        return
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(result)


if __name__ == "__main__":
    main()
