# Engine refactor: what each task did to the speed

Machine: Windows 11, Python 3.14.6. Each number is the best of 5 runs (`start` and `after-task-1`: best of 3 and 5)
made with `bench.py` on a quiet machine. The digest of every result was the same as at `start` in every column:
the refactor did not change one game result. The factor is against `start`.

| workload | start | after-task-1 | after-task-2 | after-task-3 | after-task-4 | after-task-5 | after-task-6 | final |
|---|---|---|---|---|---|---|---|---|
| simulate20 | 0.11 s | 0.11 s, same (within 3 %) | 0.11 s, same (within 3 %) | 0.11 s, 1.05x faster | 0.11 s, 1.06x faster | 0.10 s, 1.10x faster | 0.10 s, 1.12x faster | 0.11 s, 1.08x faster |
| solve5_shortest | 0.71 s | 0.71 s, same (within 3 %) | 0.71 s, same (within 3 %) | 0.68 s, 1.05x faster | 0.66 s, 1.08x faster | 0.62 s, 1.15x faster | 0.61 s, 1.16x faster | 0.62 s, 1.15x faster |
| solve5_safest | 5.85 s | 5.69 s, same (within 3 %) | 5.84 s, same (within 3 %) | 5.48 s, 1.07x faster | 5.63 s, 1.04x faster | 5.00 s, 1.17x faster | 4.99 s, 1.17x faster | 5.08 s, 1.15x faster |

In plain words: tasks 1 and 2 did not change the speed (dead code and card data only). Tasks 3 to 5 made the
engine a little faster: reading a card through `Deck.side()` and `Deck.section()` is cheaper than the long dict
lookups, and the action table is no longer built again on every call (task 5, about 1.1x). The whole refactor is
about 1.15x faster on the solver and 1.08x on the simulation (start against final).

Note: a measurement made right after the test suite can show a false slowdown of 1.4x to 2x (the machine is busy).
Wait half a minute and measure again.
