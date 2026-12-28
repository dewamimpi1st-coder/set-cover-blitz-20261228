# Set Cover Blitz: Minimum Subsets in Least CPU

[![make.fun bounty](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/dewamimpi1st-coder/set-cover-blitz-20261228/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/dewamimpi1st-coder/set-cover-blitz-20261228/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

Exact minimum set cover for batches of instances (T up to 64, universe up to
40 elements, up to 64 subsets), in pure Python 3.13 standard library, built
for least CPU time on the [make.fun bounty](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499).

## How it works

- Subsets are 40-bit integer masks; duplicates, empty and dominated subsets
  are dropped, and essential elements force their only subset.
- A greedy cover gives an upper bound; counting and largest-gains bounds give
  a lower bound. Between them, a decision DFS tests k = lower bound, then
  k + 1, and so on.
- Gains of all subsets against the uncovered mask come from 5-bit chunk
  tables over packed incidence fields: one table sum and a bytes conversion
  yield every subset's gain at once.
- Each node prunes on the top-d gains bound (the d largest gains must reach
  the uncovered count) and on a minimum-gain filter (every set in a feasible
  cover must gain at least `pop - (d - 1) * max_gain` new elements).
- Branching picks one of the rarest uncovered elements with the fewest
  viable covering sets; zero viable sets proves the node infeasible.
  Candidates are tried by gain, then rarity score, with dominated gains
  skipped and failed masks memoized.

## I/O

The grader delivers one batch as `/input/<id>.in` and reads the answers from
`/output/<id>.out` (directories overridable via `MAKEFUN_INPUT_DIR` and
`MAKEFUN_OUTPUT_DIR`). With no input file present, the program reads standard
input and writes standard output, so the brief's sample also runs:

```text
$ printf '2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n4 3\n2 0 1\n2 1 2\n1 0\n' | python3 main.py
2
-1
```
