[![make.fun · u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)
[![rank](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/stevewhy404/nonogram-blitz-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)
[![reward](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/stevewhy404/nonogram-blitz-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)

# Nonogram Blitz Solver

A fast Nonogram (Picross) solver in pure standard-library Python 3.13, written for the make.fun "Nonogram Blitz: Fastest Solver Wins" bounty.

## How it runs

The grader places one puzzle at `/input/<id>.in` and reads the answer from `/output/<id>.out`. The program takes no stdin and prints nothing:

```
python3 main.py
```

For local runs you can also pass paths explicitly:

```
python3 main.py examples/p1-practice.in /tmp/p1.out
```

Input format: `N` on the first line, then one clue line per row (top to bottom), then one clue line per column (left to right). A clue is the run lengths separated by single spaces; an empty line means no filled cells. Output: `N` lines of `#` (filled) and `.` (empty).

## How it solves

Each line is solved exactly with a prefix/suffix dynamic program over its clue: for every cell the DP decides whether some consistent placement fills it and whether some consistent placement leaves it empty. Cells forced one way in every placement are fixed, and rows and columns propagate to a fixed point through a worklist, with row and column bitmasks kept in sync. Bitmask (integer) operations keep the hot path free of per-cell string work. Every hidden puzzle is line-logic solvable, so propagation alone fixes the whole grid; a node-budgeted depth-first search covers any leftover unknown cell instead of failing.

## Speed

On the kit's 26x26 practice puzzle the whole process takes about 0.07 s wall (about 0.04–0.07 s of solver time) on this machine, and 0.04–0.06 s on self-made line-solvable random 26x26 puzzles — comfortably inside the 0.8 s per-test cap.
