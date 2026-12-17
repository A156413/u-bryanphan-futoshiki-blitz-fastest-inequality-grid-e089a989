# Futoshiki Blitz — Inequality Bounds at Full Speed

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/A156413/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/A156413/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A fast Python (stdlib-only) solver for batches of Futoshiki puzzles:
fill each N×N grid (4 ≤ N ≤ 8) with 1..N once per row and column,
keeping the givens and satisfying every `<` inequality clue.

Every cell carries a bitmask domain. A work queue propagates singleton
removal across row/column peers, inequality bounds through empty cells
(`a < b` forces `b` above `min(a)` and `a` below `max(b)`, chained
through the queue), hidden singles, and naked pairs; search then
branches on the most constrained cell (MRV).

## Run

Grading layout: reads the batch from `/input/<id>.in`, writes solved
grids to `/output/<id>.out`.

By hand, the same program reads stdin and writes stdout:

```sh
python3 main.py < sample.txt
```

Input: line 1 is `T`; each puzzle is `N K`, then N grid rows
(0 = empty), then K lines `r1 c1 r2 c2` meaning
`grid[r1][c1] < grid[r2][c2]`. Output: each solved grid as N lines of
space-separated integers, in input order.

<sub>Entered on [make.fun](https://make.fun/?ref=vr99z7h1&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>
