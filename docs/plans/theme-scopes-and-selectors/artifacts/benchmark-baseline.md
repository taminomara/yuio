# Benchmark Baseline: Theme scopes and selectors

These are the numbers `scripts/bench_theme` gives on today's theme lookup code. The end of the work runs the same
script again, the same way, and compares against them.

- **Commit:** `c6e2492`, with the script's output checks on top. The library code is unchanged since `7870a9c`.
- **CPU:** 13th Gen Intel(R) Core(TM) i9-13900H, which mixes performance and efficiency cores.
- **Interpreters:** Python 3.15.2 and Python 3.10.22.

## How these numbers were taken

Each command ran three times from the repository root, alternating between the interpreters, with the process pinned
to logical CPU 4:

```shell
taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat 15
taskset -c 4 uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme --repeat 15
```

- CPU 4 is a performance core with the highest maximum frequency on this machine, 5.4 GHz, as
  `lscpu --all --extended` reports it. On another machine, pick the core with the highest `MAXMHZ` the same way.
- No test suite was running. Desktop programs were, and so was an `ansible-playbook` run, at about 13% of one core, for
  at least the start of the runs. Before a later run, check with `ps -eo psr,pcpu,args --sort=-pcpu | head` that no
  CPU-heavy job is running.
- `NO_COLOR`, `FORCE_COLOR`, `FORCE_NO_COLOR` and `YUIO_THEME_PATH` were unset. They must be unset for any later run.
- Unpinned numbers are not comparable with these.
- Before timing a workload, the script runs it once and checks its output. That run also absorbs first-use imports,
  so a run's maximum holds no warm-up.
- `help_screen` draws through `yuio.io`'s process-wide state, not the theme the script passes it, so it measures a
  theme that is already warm.

## Baseline on main

The numbers were taken on the feature branch after the `line_width` move and before any engine code.

Times are in milliseconds. Each run's cell gives the median, then that run's minimum and maximum. The import row gives
the median self time of `yuio.theme` under `-X importtime`. The noise band runs from the lowest to the highest of the
three medians, with its width as a share of the lowest.

### Python 3.15.2

| Workload | Run 1 | Run 2 | Run 3 | Noise band |
| --- | ---: | ---: | ---: | ---: |
| highlight | 35.46 (34.91–36.47) | 38.39 (36.44–40.26) | 35.10 (34.55–37.94) | 35.10–38.39 (9.4%) |
| markdown | 3.45 (3.30–3.56) | 3.60 (3.47–3.70) | 3.40 (3.32–3.49) | 3.40–3.60 (5.9%) |
| messages | 159.16 (156.50–173.70) | 162.87 (159.33–172.46) | 153.24 (152.45–160.13) | 153.24–162.87 (6.3%) |
| choice | 260.99 (259.59–270.29) | 267.95 (259.78–276.65) | 254.42 (253.15–257.64) | 254.42–267.95 (5.3%) |
| tasks | 256.11 (253.87–261.38) | 261.50 (259.48–265.03) | 247.77 (245.04–252.89) | 247.77–261.50 (5.5%) |
| help_screen | 63.82 (61.87–67.81) | 62.88 (61.94–64.91) | 60.82 (59.81–61.96) | 60.82–63.82 (4.9%) |
| import yuio.theme | 1.089 | 1.129 | 1.053 | 1.053–1.129 (7.2%) |

### Python 3.10.22

| Workload | Run 1 | Run 2 | Run 3 | Noise band |
| --- | ---: | ---: | ---: | ---: |
| highlight | 46.23 (45.36–47.06) | 46.62 (46.17–51.93) | 45.02 (44.56–46.02) | 45.02–46.62 (3.6%) |
| markdown | 5.90 (5.74–6.13) | 6.00 (5.89–6.10) | 5.84 (5.69–5.97) | 5.84–6.00 (2.7%) |
| messages | 266.71 (262.68–280.64) | 261.56 (259.04–266.35) | 257.73 (255.77–260.66) | 257.73–266.71 (3.5%) |
| choice | 481.08 (467.89–492.01) | 481.03 (471.18–489.25) | 469.30 (463.03–473.87) | 469.30–481.08 (2.5%) |
| tasks | 446.28 (442.66–457.16) | 442.96 (437.80–446.04) | 435.29 (431.49–440.62) | 435.29–446.28 (2.5%) |
| help_screen | 101.43 (100.01–104.63) | 99.74 (98.80–103.70) | 99.55 (98.59–103.99) | 99.55–101.43 (1.9%) |
| import yuio.theme | 0.992 | 0.976 | 0.991 | 0.976–0.992 (1.6%) |

### Noise

Pinning does not keep the runs inside one another's spread. For every workload on both interpreters, some run's median
falls outside another run's minimum–maximum range. The noise band is therefore what the end run is judged against.

Three unpinned runs per interpreter, taken right after these, moved about as much: their bands were 4.5% to 8.4% wide
under Python 3.15 and 0.3% to 14.2% under Python 3.10.

### Import with the collector off

Added during Task 10a. `scripts/bench_theme` now prints a second import line, `import yuio.theme (gc off)`: the same
`-X importtime` self time, with `gc.disable()` run before the import. With the collector on, the self time also holds any
cyclic garbage collector pass that happens to run while the module is imported.

These numbers were taken on the pre-engine code `421ff71`, interleaved with the branch head at the commit that added this
section, on the same Python 3.15.2 and 3.10.22. Each round ran `scripts/bench_theme --repeat 15` four times, pinned to
logical CPU 4 and each started once CPUs 4 and 5 were idle: 3.15 pre-engine, 3.15 head, 3.10 pre-engine, 3.10 head. The
pre-engine runs used the head's script against an export of `421ff71`'s `yuio/` package, through `PYTHONPATH` and the
working directory. Times are medians in milliseconds.

| Interpreter | Line | Run 1 | Run 2 | Run 3 | Noise band |
| --- | --- | ---: | ---: | ---: | ---: |
| 3.15 | import yuio.theme (gc off) | 1.079 | 1.088 | 1.083 | 1.079–1.088 (0.8%) |
| 3.15 | import yuio.theme | 1.058 | 1.081 | 1.086 | 1.058–1.086 (2.6%) |
| 3.10 | import yuio.theme (gc off) | 0.978 | 0.976 | 0.987 | 0.976–0.987 (1.1%) |
| 3.10 | import yuio.theme | 0.943 | 0.951 | 0.968 | 0.943–0.968 (2.7%) |

## Pass criteria

From the feature plan's [What "efficient" has to pass](../feature-implementation-plan.md#what-efficient-has-to-pass),
checked on Python 3.10 and 3.15:

- No workload is slower than its baseline beyond the spread these runs show.
- The import of `yuio.theme` takes at most 1 ms more than its baseline.

The import budget is judged with the collector off: measure the `import yuio.theme (gc off)` line at the head and at the
pre-engine commit `421ff71` in the same session, pinned and interleaved (the collector-off section above says how the
earlier interleaved runs were taken), and the head must be at most 1 ms above. Report the collector-on line and the
recorded collector-off baseline beside it. A collector-on line above the collector-off line by about 1.5 ms on 3.15 is
one collector pass landing inside the measured line, not a regression.

From unit 5 on, the import is reported and not gated. The maintainer dropped the import criterion after the engine landed: "Optimizing import timings is out of scope here." The engine's own import cost, about 0.9 ms with the collector off, stays as it is, rules stay parsed when a theme class is created, and units 5 to 11 do not gate on import time.

## After the engine

- **Commit:** `699c623`. When these numbers were taken, the library code and `scripts/bench_theme` were those of that
  commit; its library changes over `02b0de8` are docstrings only.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22.
- **How:** as "How these numbers were taken" says: the same two commands from the repository root, three runs per
  interpreter, alternating, pinned to logical CPU 4, with `--repeat 15`. `NO_COLOR`, `FORCE_COLOR`, `FORCE_NO_COLOR` and
  `YUIO_THEME_PATH` were unset. No test suite or other CPU-heavy job ran: checked with `top` rather than the `ps` command
  the method names, the machine was 99% idle with desktop programs only, and each run started once CPUs 4 and 5 had been
  idle for a second.

A workload counts as slower when the median of its three runs is above the top of its baseline band. Times are in
milliseconds, in the same form as the baseline.

### Python 3.15.2 after the engine

| Workload | Run 1 | Run 2 | Run 3 | Median | Baseline band | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| highlight | 32.65 (31.90–34.29) | 34.49 (33.50–35.77) | 34.74 (33.65–37.00) | 34.49 | 35.10–38.39 | below the band |
| markdown | 3.30 (3.17–4.45) | 3.59 (3.29–4.63) | 3.45 (3.30–4.49) | 3.45 | 3.40–3.60 | inside |
| messages | 145.15 (142.72–149.31) | 151.25 (149.15–154.83) | 152.16 (150.37–154.88) | 151.25 | 153.24–162.87 | below the band |
| choice | 244.95 (242.42–251.71) | 247.82 (244.95–254.61) | 250.70 (248.31–254.86) | 247.82 | 254.42–267.95 | below the band |
| tasks | 245.84 (242.63–251.85) | 248.38 (245.05–254.38) | 248.55 (245.69–252.97) | 248.38 | 247.77–261.50 | inside |
| help_screen | 59.95 (58.55–60.81) | 61.56 (60.52–70.97) | 61.29 (60.64–64.25) | 61.29 | 60.82–63.82 | inside |
| import yuio.theme | 3.439 | 3.519 | 3.574 | 3.519 | 1.053–1.129 | collector on, see below |
| import yuio.theme (gc off) | 1.912 | 1.955 | 1.962 | 1.955 | 1.079–1.088 | judged below |

### Python 3.10.22 after the engine

| Workload | Run 1 | Run 2 | Run 3 | Median | Baseline band | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| highlight | 44.62 (43.61–45.63) | 45.01 (43.90–66.57) | 45.39 (44.35–47.66) | 45.01 | 45.02–46.62 | below the band |
| markdown | 5.80 (5.44–9.74) | 5.89 (5.53–9.72) | 5.95 (5.58–9.78) | 5.89 | 5.84–6.00 | inside |
| messages | 250.82 (248.10–254.02) | 252.52 (250.54–256.42) | 255.43 (252.91–257.49) | 252.52 | 257.73–266.71 | below the band |
| choice | 452.47 (446.55–458.24) | 461.36 (454.42–468.33) | 464.14 (452.36–471.55) | 461.36 | 469.30–481.08 | below the band |
| tasks | 424.78 (420.63–432.09) | 434.21 (430.09–438.02) | 433.80 (430.33–443.48) | 433.80 | 435.29–446.28 | below the band |
| help_screen | 99.53 (98.17–103.00) | 100.79 (99.36–105.51) | 100.99 (100.28–105.48) | 100.79 | 99.55–101.43 | inside |
| import yuio.theme | 1.950 | 1.978 | 1.964 | 1.964 | 0.976–0.992 | collector on, see below |
| import yuio.theme (gc off) | 1.829 | 1.804 | 1.832 | 1.829 | 0.976–0.987 | judged below |

No workload is slower on either interpreter. The maximum of every `markdown` run is well above its median, about 4.5 ms
on 3.15 and 9.7 ms on 3.10, where the baseline's maxima stayed under 3.8 ms and 6.2 ms. In the interleaved rounds below,
`421ff71` showed such a maximum once, 9.29 ms on 3.10. The verdicts go by the medians.

### Import after the engine, interleaved with `421ff71`

Taken right after the runs above, as the collector-off section says: three rounds, each running
`scripts/bench_theme --repeat 15` four times in the order 3.15 pre-engine, 3.15 head, 3.10 pre-engine, 3.10 head, pinned
to logical CPU 4 and each started once CPUs 4 and 5 were idle. The pre-engine runs used the head's script against an
export of `421ff71`'s `yuio/` package, through `PYTHONPATH` and the working directory. Each cell gives `421ff71`, then the
head, then the difference.

| Interpreter | Line | Round 1 | Round 2 | Round 3 |
| --- | --- | ---: | ---: | ---: |
| 3.15 | import yuio.theme (gc off) | 1.101 → 1.973 (+0.872) | 1.080 → 1.978 (+0.898) | 1.069 → 1.964 (+0.895) |
| 3.15 | import yuio.theme | 1.088 → 3.534 | 1.066 → 3.666 | 1.094 → 3.530 |
| 3.10 | import yuio.theme (gc off) | 0.946 → 1.829 (+0.883) | 0.949 → 1.795 (+0.846) | 0.968 → 1.829 (+0.861) |
| 3.10 | import yuio.theme | 0.952 → 1.984 | 0.974 → 1.984 | 0.959 → 1.989 |

- The import is inside its budget on both interpreters. With the collector off, the head is 0.87–0.90 ms above `421ff71`
  on 3.15 and 0.85–0.88 ms above on 3.10, against a budget of 1 ms.
- Against the recorded collector-off baseline, 1.079–1.088 on 3.15 and 0.976–0.987 on 3.10, the head's collector-off
  line is 0.88–0.90 ms and 0.81–0.85 ms above.
- In every head run, in these rounds and in the runs above, the collector-on line on 3.15 sits 1.53–1.69 ms above the
  collector-off line: one collector pass inside the measured line. On 3.10 it sits 0.12–0.19 ms above.
- The docstrings `699c623` adds cost 0.03–0.05 ms of the 3.15 import and nothing measurable on 3.10. That was measured
  with the import lines alone, `02b0de8` interleaved with `699c623`'s code, three rounds.
- The workloads in these rounds agree with the runs above. Over the three rounds, the head's median is between 2.0%
  faster and 3.2% slower than `421ff71`'s on every workload. The ones about 3% slower are `markdown` on both
  interpreters and `help_screen` on 3.10, and each of them stays inside its baseline band in the runs above.

### Compile of a fresh default theme

`yuio.theme.DefaultTheme()._compiled()`, timed with `timeit` as 7 repeats of 2000 calls, five runs per interpreter,
alternating, pinned to logical CPU 4. Reported, not gated; the feature plan's budget is about 0.05 ms.

| Interpreter | Medians of the five runs | Best |
| --- | ---: | ---: |
| 3.15 | 47.4–48.3 µs | 47.0 µs |
| 3.10 | 59.6–60.8 µs | 59.2 µs |

## Unit 5, Highlighters

- **Code:** `2b9e6b0`, the commit that adds this section: the highlighters on scopes and the 24 path entries deleted.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22, on mains power.
- **How:** as "How these numbers were taken" says, with `NO_COLOR`, `FORCE_COLOR`, `FORCE_NO_COLOR` and
  `YUIO_THEME_PATH` unset. Before each run a wait of up to 120 seconds looked for CPUs 4 and 5 both under 5% busy for
  one second. It timed out before five of the six absolute runs and succeeded before each of the twelve comparison
  runs.

The bands were judged by comparison, because the machine was not in the state the bands were taken in. A browser held
about one full core throughout and was seen on CPU 4 before runs. During the absolute runs a test suite of another
project also ran, its processes seen on CPU 4 at times, and five of the six runs started without CPUs 4 and 5 going
idle. The comparison rounds ran after that suite had finished, and each of their runs started on idle CPUs. In those
rounds `421ff71` itself measures 4.0% to 15.8% above the top of its own band on 3.15 and 13.7% to 18.2% above on 3.10.

### Absolute runs

Times are in milliseconds, in the same form as the baseline.

**Python 3.15.2**

| Workload | Run 1 | Run 2 | Run 3 | Median | Baseline band | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| highlight | 39.17 (37.16–40.35) | 55.83 (53.07–58.81) | 47.53 (44.43–47.86) | 47.53 | 35.10–38.39 | above the band (+23.8%) |
| markdown | 4.25 (4.05–5.90) | 5.93 (5.62–8.19) | 5.03 (4.78–6.87) | 5.03 | 3.40–3.60 | above the band (+39.7%) |
| messages | 172.11 (168.58–176.32) | 239.31 (234.14–250.01) | 206.51 (194.91–234.84) | 206.51 | 153.24–162.87 | above the band (+26.8%) |
| choice | 304.65 (296.38–311.38) | 429.59 (414.33–467.85) | 364.77 (333.09–405.81) | 364.77 | 254.42–267.95 | above the band (+36.1%) |
| tasks | 294.62 (286.39–303.59) | 414.15 (411.26–423.45) | 343.56 (340.97–357.46) | 343.56 | 247.77–261.50 | above the band (+31.4%) |
| help_screen | 77.06 (76.06–80.76) | 104.02 (101.85–108.12) | 87.95 (84.83–90.67) | 87.95 | 60.82–63.82 | above the band (+37.8%) |
| import yuio.theme | 5.687 | 7.265 | 6.524 | 6.524 | — | reported |
| import yuio.theme (gc off) | 3.031 | 4.157 | 3.581 | 3.581 | — | reported |

**Python 3.10.22**

| Workload | Run 1 | Run 2 | Run 3 | Median | Baseline band | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| highlight | 97.02 (96.06–100.00) | 66.02 (61.31–67.49) | 64.00 (62.92–66.96) | 66.02 | 45.02–46.62 | above the band (+41.6%) |
| markdown | 13.45 (12.69–20.70) | 8.51 (8.08–13.75) | 8.33 (8.10–13.96) | 8.51 | 5.84–6.00 | above the band (+41.8%) |
| messages | 537.85 (528.74–580.21) | 358.01 (340.88–371.58) | 355.33 (345.23–361.71) | 358.01 | 257.73–266.71 | above the band (+34.2%) |
| choice | 997.01 (959.37–1049.43) | 676.44 (652.22–719.30) | 673.99 (660.28–725.62) | 676.44 | 469.30–481.08 | above the band (+40.6%) |
| tasks | 923.04 (904.20–943.70) | 621.68 (600.44–643.90) | 618.04 (597.64–646.35) | 621.68 | 435.29–446.28 | above the band (+39.3%) |
| help_screen | 230.05 (218.12–246.07) | 145.84 (139.72–152.86) | 148.26 (141.74–155.31) | 148.26 | 99.55–101.43 | above the band (+46.2%) |
| import yuio.theme | 5.401 | 3.531 | 3.567 | 3.567 | — | reported |
| import yuio.theme (gc off) | 5.043 | 3.312 | 3.341 | 3.341 | — | reported |

### Comparison with `421ff71`, interleaved

Three rounds, each running `--repeat 15` four times in the order 3.15 `421ff71`, 3.15 head, 3.10 `421ff71`, 3.10 head,
pinned and checked as above. Each tree ran its own `scripts/bench_theme` against its own `yuio`: `421ff71` from an export
of the commit, with `PYTHONPATH` and the working directory at the export and `uv run --project` at the worktree; the head
from the repository root. `yuio.theme.__file__` resolved to each tree's own file under both interpreters. The
`highlight` workload highlights each tree's own `yuio/hl.py`, which is 2.3% longer at the head (59,670 bytes against
58,300). The gate allows the head's median to sit above `421ff71`'s by at most the width of the workload's noise band.
Times are medians of the three rounds, in milliseconds.

| Interpreter | Workload | `421ff71` | Head | Head vs `421ff71` | Allowed | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 3.15 | highlight | 39.91 | 39.84 | -0.2% | +9.4% | pass |
| 3.15 | markdown | 4.09 | 4.28 | +4.6% | +5.9% | pass |
| 3.15 | messages | 184.84 | 171.12 | -7.4% | +6.3% | pass |
| 3.15 | choice | 308.05 | 309.30 | +0.4% | +5.3% | pass |
| 3.15 | tasks | 298.57 | 299.76 | +0.4% | +5.5% | pass |
| 3.15 | help_screen | 73.89 | 75.98 | +2.8% | +4.9% | pass |
| 3.15 | import yuio.theme | 1.325 | 5.618 | — | — | reported |
| 3.10 | highlight | 53.37 | 54.13 | +1.4% | +3.6% | pass |
| 3.10 | markdown | 6.99 | 7.05 | +0.9% | +2.7% | pass |
| 3.10 | messages | 303.12 | 303.70 | +0.2% | +3.5% | pass |
| 3.10 | choice | 553.14 | 553.79 | +0.1% | +2.5% | pass |
| 3.10 | tasks | 512.36 | 512.79 | +0.1% | +2.5% | pass |
| 3.10 | help_screen | 119.93 | 124.08 | +3.5% | +1.9% | above |
| 3.10 | import yuio.theme | 1.224 | 3.095 | — | — | reported |

Per-round medians (`421ff71`; head):

- 3.15
  - highlight: 42.40, 39.57, 39.91; 39.12, 39.85, 39.84
  - markdown: 4.12, 4.09, 3.97; 4.21, 4.28, 4.49
  - messages: 186.98, 184.84, 183.31; 169.72, 171.12, 173.87
  - choice: 308.05, 304.95, 309.90; 310.30, 309.30, 302.86
  - tasks: 320.17, 298.57, 297.79; 299.76, 300.40, 298.92
  - help_screen: 73.89, 73.03, 76.43; 75.98, 74.38, 77.02
  - import yuio.theme: 1.325, 1.315, 1.465; 5.618, 5.544, 5.619
- 3.10
  - highlight: 53.95, 53.37, 51.95; 54.09, 54.13, 54.37
  - markdown: 7.46, 6.99, 6.77; 6.90, 7.21, 7.05
  - messages: 303.12, 301.91, 318.94; 295.73, 306.56, 303.70
  - choice: 562.03, 553.14, 543.44; 544.35, 553.79, 556.21
  - tasks: 515.56, 512.36, 509.75; 512.79, 512.71, 516.86
  - help_screen: 119.68, 119.93, 123.81; 122.71, 125.94, 124.08
  - import yuio.theme: 1.195, 1.224, 1.237; 2.938, 3.112, 3.095

`421ff71`'s script prints no collector-off import line, so the table has none to compare.

### Attribution run, interleaved with `94e7d7b` and `421ff71`

Taken after the comparison rounds, from 01:29 to 01:51, to see how much of the head's distance from `421ff71` the
unit's base `94e7d7b` already has. It is a measurement, not a re-take of the gate. Three trees ran: `421ff71`,
`94e7d7b` and the head `2b9e6b0`, each with its own `scripts/bench_theme` against its own `yuio`, as in the comparison.
Five rounds, each running `--repeat 15` for the three trees on 3.10 and then on 3.15, pinned and checked as above, with
the order of the trees rotated by one each round: round 1 ran `421ff71`, `94e7d7b`, head; round 2 `94e7d7b`, head,
`421ff71`; round 3 head, `421ff71`, `94e7d7b`; rounds 4 and 5 as rounds 1 and 2.

- Mains power throughout, and no other project's CPU-heavy job. The browser held about one core all session and sat on
  CPU 4 at the checks before two runs: round 1 3.10 `421ff71` and round 3 3.15 `94e7d7b`.
- The idle wait timed out after 120 seconds before 3 of the 30 runs: round 2 3.15 head, round 3 3.15 `421ff71` and
  round 4 3.10 `421ff71`.
- From round 4's 3.10 `94e7d7b` run on, every run measured 7.8% to 14.1% faster than the same tree's median of rounds 1
  to 3, on every workload and both interpreters. Round 4's 3.10 `421ff71` run, one of the three above, measured between
  3.9% faster and 1.3% slower than its rounds 1 to 3.

Times are medians of the five rounds, in milliseconds. Allowed is the width of the workload's noise band, as in the
comparison.

| Interpreter | Workload | `421ff71` | `94e7d7b` | Head | Head vs `94e7d7b` | Head vs `421ff71` | `94e7d7b` vs `421ff71` | Allowed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.15 | highlight | 38.12 | 38.67 | 38.86 | +0.5% | +1.9% | +1.4% | +9.4% |
| 3.15 | markdown | 3.78 | 4.02 | 4.20 | +4.5% | +11.1% | +6.3% | +5.9% |
| 3.15 | messages | 181.18 | 175.88 | 169.94 | -3.4% | -6.2% | -2.9% | +6.3% |
| 3.15 | choice | 297.45 | 300.00 | 297.34 | -0.9% | -0.0% | +0.9% | +5.3% |
| 3.15 | tasks | 296.16 | 292.10 | 295.22 | +1.1% | -0.3% | -1.4% | +5.5% |
| 3.15 | help_screen | 73.43 | 75.87 | 73.35 | -3.3% | -0.1% | +3.3% | +4.9% |
| 3.10 | highlight | 51.53 | 50.49 | 51.32 | +1.6% | -0.4% | -2.0% | +3.6% |
| 3.10 | markdown | 6.68 | 6.62 | 6.86 | +3.6% | +2.7% | -0.9% | +2.7% |
| 3.10 | messages | 310.19 | 306.08 | 299.89 | -2.0% | -3.3% | -1.3% | +3.5% |
| 3.10 | choice | 551.67 | 546.57 | 550.42 | +0.7% | -0.2% | -0.9% | +2.5% |
| 3.10 | tasks | 513.07 | 513.39 | 511.46 | -0.4% | -0.3% | +0.1% | +2.5% |
| 3.10 | help_screen | 120.36 | 122.15 | 123.66 | +1.2% | +2.7% | +1.5% | +1.9% |

Paired ratios for `help_screen` on 3.10 and `markdown` on both interpreters: each round's ratio of the two trees'
medians, then the median of the five ratios. The per-round medians, in milliseconds:

| Interpreter | Workload | Tree | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3.10 | help_screen | `421ff71` | 120.36 | 119.72 | 126.85 | 121.96 | 108.59 |
| 3.10 | help_screen | `94e7d7b` | 125.24 | 122.31 | 122.15 | 109.50 | 109.85 |
| 3.10 | help_screen | head | 125.75 | 123.66 | 125.08 | 108.62 | 111.19 |
| 3.10 | markdown | `421ff71` | 7.26 | 6.64 | 6.95 | 6.68 | 6.11 |
| 3.10 | markdown | `94e7d7b` | 7.18 | 7.01 | 6.62 | 6.42 | 6.26 |
| 3.10 | markdown | head | 7.06 | 6.86 | 6.96 | 6.34 | 6.25 |
| 3.15 | markdown | `421ff71` | 3.93 | 3.96 | 3.78 | 3.50 | 3.57 |
| 3.15 | markdown | `94e7d7b` | 4.20 | 4.13 | 4.02 | 3.79 | 3.70 |
| 3.15 | markdown | head | 4.37 | 4.20 | 4.27 | 3.73 | 3.75 |

Each cell gives the paired ratio, then the difference of the medians of five from the table above:

| Interpreter | Workload | Head vs `94e7d7b` | Head vs `421ff71` | `94e7d7b` vs `421ff71` |
| --- | --- | ---: | ---: | ---: |
| 3.10 | help_screen | +1.1% (+1.2%) | +2.4% (+2.7%) | +1.2% (+1.5%) |
| 3.10 | markdown | -1.2% (+3.6%) | +0.1% (+2.7%) | -1.1% (-0.9%) |
| 3.15 | markdown | +1.7% (+4.5%) | +6.6% (+11.1%) | +6.3% (+6.3%) |

### What the timed calls run

Counted with `scripts/bench_theme` loaded as a module and the four variables unset, with the same counts on both
interpreters: every workload's checked run first, as the script runs them, then one timed call of each, with a fresh
terminal and `DefaultTheme`. Counts are per call. `hl` opened counts calls of `SyntaxHighlighter.highlight`, which
opens `hl[syntax=…]`.

| Workload | `hl` opened | `_HighlightContext` | `ReprContext.hl` | `ReprContext._print_plain` | `_Compiled` built |
| --- | ---: | ---: | ---: | ---: | ---: |
| highlight | 1 | 1 | 0 | 0 | 1 |
| markdown | 12 | 1 | 0 | 0 | 1 |
| messages | 6000 | 6000 | 0 | 8000, 6000 highlighted | 1 |
| choice | 0 | 0 | 0 | 0 | 1 |
| tasks | 0 | 0 | 0 | 5, none highlighted | 1 |
| help_screen | 0 | 0 | 180, none highlighted | 120, none highlighted | 0 |

- `help_screen`: `HELP_APP` sets no `usage=`, so `App.usage` is empty and help builds the usage line itself, 20 times
  per call; the `sh-usage` highlighter never runs. Help prints through `yuio.io` into the redirected `StringIO`, whose
  terminal has no color support, so `ReprContext.hl` and `_print_plain` take their unhighlighted branch, which this
  unit did not change. Apart from reading `DefaultTheme`'s tables, `help_screen` runs none of this unit's changed
  code. It builds no `_Compiled` during a timed call; the two it builds come in its first run, the script's untimed
  check.
- `markdown`: each of its 12 code blocks, 11 from `CONTRIBUTING.md` and 1 from `README.md`, goes through
  `doc.Formatter._format_Code`, the tint and `hl[syntax=…]`. Only the `README.md` block, `sh`, is tokenized; the 11
  others are `shell`, which no highlighter is registered for.
- Every workload but `help_screen` compiles a fresh `DefaultTheme`, rules included, once per timed call.
  `DefaultTheme()._compiled()` took 79.4 µs at the head and 68.5 µs at `94e7d7b` on 3.10, best of 7 × 2000 calls, in
  the comparison's session.
- This unit's highlighted paths got cheaper. On 3.10, pinned, best of 7 × 5000 calls, three rounds alternating
  `94e7d7b` and the head: a `sh-usage` usage line took 82.9–83.8 µs at `94e7d7b` and 70.8–73.6 µs at the head;
  `ReprContext.hl` with highlighting on, of `'stable'`, `4` and `PosixPath('.cache')`, took 19.8–22.1, 11.3–11.5 and
  37.6–37.9 µs at `94e7d7b` and 16.4–17.2, 9.4–10.2 and 26.0–26.6 µs at the head. `help_screen` runs neither path.

### Verdict

- By the comparison rule, on medians, `help_screen` on 3.10 is above its allowance of +1.9% in both runs: +3.5% in the
  comparison's three rounds and +2.7% in the attribution run's five. `markdown` on 3.15 is above its allowance of
  +5.9% in the attribution run (+11.1% on medians, +6.6% paired) but not in the comparison (+4.6%). In the attribution
  run, `94e7d7b` itself is above the `markdown` 3.15 allowance against `421ff71` (+6.3% on medians and paired), and
  `markdown` on 3.10 is just inside its allowance on medians, +2.69% against +2.74% (+0.1% paired). Every other pair is
  inside its allowance in both runs.
- Of the two pairs above their allowance, `markdown` is the one whose timed path reaches this unit's code. This unit's
  own share there, the head against `94e7d7b` in the attribution run, is +1.7% paired (+4.5% on medians) on 3.15 and
  -1.2% paired (+3.6% on medians) on 3.10.
- `help_screen` runs none of this unit's changed code apart from reading `DefaultTheme`'s tables. Of its 3.10 distance
  from `421ff71` in the attribution run, `94e7d7b` already has about half: +1.5% of the head's +2.7% on medians, and
  +1.2% of the head's +2.4% paired. An interleaved comparison of the head with `94e7d7b`, taken right after the
  comparison rounds, could not measure it on 3.10: two of its three 3.10 head runs were 5–13% slower than the second
  on `messages`, `choice`, `tasks` and `help_screen`, and `choice` and `tasks` run no highlighter. Right after the
  engine, the section "Import after the engine, interleaved with `421ff71`" already put `help_screen` on 3.10 about 3%
  above `421ff71`.
- The allowance for `help_screen` on 3.10, its band's width of 1.9%, is narrower than this session's own noise:
  `421ff71`'s three rounds in the comparison spread 3.5%, from 119.68 to 123.81 ms.
- `highlight`, the workload this unit moves, is inside its allowance on both interpreters in both runs, while
  highlighting a 2.3% longer file. Against `421ff71` it is -0.2% in the comparison and +1.9% in the attribution run on
  3.15, and +1.4% and -0.4% on 3.10.
- The gate is recorded as not passed. The maintainer decides: re-run the absolute runs on an idle machine, or hand the
  unit to `software-architect`.

## Unit 6, Strings and Descriptions

- **Code:** `ecc9306`. Its library code is that of `a77f633`; `ecc9306` changes only `CHANGELOG.md`.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22, on mains power.
- **How:** three absolute runs per interpreter as "How these numbers were taken" says, then five paired rounds of
  `--repeat 15` over `421ff71`, `a671d37` (this unit's base) and the head, the tree order rotated by one each round,
  each tree on 3.15 then 3.10, each with its own `scripts/bench_theme` and `yuio` as in unit 5's comparison. Every run
  was pinned to CPU 4 with the four variables unset, and started once CPUs 4 and 5 had been under 5% busy for one
  second (waits of 1–60 s, none timed out). The browser held a full core throughout and sat on CPU 4 or 5 just before 10
  of the 36 runs; no other project's job ran. In the paired rounds `421ff71` itself measures up to 4.4% above the top
  of its band on 3.15 and up to 7.7% on 3.10, so the gate is the paired ratio.

Median of three is the absolute runs' median in milliseconds; it sits above the band for four workloads on 3.15 and
five on 3.10. A ratio is the median of the five per-round ratios of the two trees' medians. The verdict is on the head
against `a671d37`: up to 1.02 passes.

| Interpreter | Workload | Median of three | Baseline band | Head / `a671d37` | Head / `421ff71` | Band width | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 3.15 | highlight | 34.53 | 35.10–38.39 | 0.998 | 1.004 | 9.4% | pass |
| 3.15 | markdown | 3.77 | 3.40–3.60 | 0.990 | 1.067 | 5.9% | pass |
| 3.15 | messages | 138.70 | 153.24–162.87 | 0.905 | 0.834 | 6.3% | pass |
| 3.15 | choice | 272.60 | 254.42–267.95 | 1.017 | 0.991 | 5.3% | pass |
| 3.15 | tasks | 265.71 | 247.77–261.50 | 1.006 | 0.995 | 5.5% | pass |
| 3.15 | help_screen | 65.43 | 60.82–63.82 | 0.965 | 0.985 | 4.9% | pass |
| 3.10 | highlight | 47.73 | 45.02–46.62 | 0.997 | 1.026 | 3.6% | pass |
| 3.10 | markdown | 6.26 | 5.84–6.00 | 1.000 | 1.036 | 2.7% | pass |
| 3.10 | messages | 248.97 | 257.73–266.71 | 0.932 | 0.900 | 3.5% | pass |
| 3.10 | choice | 504.52 | 469.30–481.08 | 0.990 | 0.996 | 2.5% | pass |
| 3.10 | tasks | 464.00 | 435.29–446.28 | 0.992 | 0.986 | 2.5% | pass |
| 3.10 | help_screen | 106.91 | 99.55–101.43 | 0.972 | 0.990 | 1.9% | pass |

- The unit passes on both interpreters: no own-cost ratio is above 1.017. `messages`, which runs this unit's
  `colorize` and repr code, is faster by 9.5% on 3.15 and 6.8% on 3.10; `help_screen`, which draws the description
  nodes, by 3.5% and 2.8%.
- Cumulatively, not gated: `markdown` is above its band width on both interpreters, 1.067 on 3.15 and 1.036 on 3.10.
  `a671d37` already has it against `421ff71`, 1.078 and 1.025; this unit's own ratios there are 0.990 and 1.000. Every
  other cumulative ratio is inside its band width.

### Text in a coloured place

`bench_theme` renders `messages` and `help_screen` at the root, where this unit's new lays are skipped, but a
`yuio.io` message renders inside the tint of its `msg/text:{tag}` color. The final review found that case slower, so
these cases, from its probes `micro_probe.py` and `micro_bench_msg.py` on a true-color dark terminal, are reported
beside the gate, not gated. Five rounds of `a671d37` then the head, pinned and checked as above; on 3.10 the `test`
group was added, because the probes import `test.conftest`. Times are medians of five best-of-7 times in µs; a ratio is
the median of the five per-round ratios.

| Case | 3.15 `a671d37` | 3.15 head | 3.15 ratio | 3.10 `a671d37` | 3.10 head | 3.10 ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| tag, `Or` and code span in `error` | 81.5 | 89.0 | 1.092 | 151.4 | 159.1 | 1.058 |
| `%#r` of a dict in `error` | 190.1 | 195.7 | 1.026 | 357.3 | 373.9 | 1.023 |
| `%r` of a dict in `error` | 53.5 | 68.8 | 1.281 | 109.6 | 134.3 | 1.232 |
| description node at the root | 40.3 | 39.5 | 0.975 | 75.1 | 77.6 | 1.016 |
| description node in `error` | 80.5 | 124.6 | 1.551 | 137.9 | 208.1 | 1.508 |
| `Hr` in `error` | 41.1 | 44.9 | 1.092 | 73.1 | 77.4 | 1.059 |
| `colorize`, tag and code span, root | 8.7 | 9.5 | 1.092 | 15.3 | 18.1 | 1.203 |
| bench `messages` string, root | 134.3 | 118.2 | 0.878 | 257.8 | 232.9 | 0.894 |
| bench `messages` string in `info` | 186.6 | 190.6 | 1.021 | 334.4 | 339.5 | 1.019 |
| `%r` of a dict in `info` | 43.5 | 56.3 | 1.278 | 88.8 | 107.5 | 1.228 |

- In the gate's words, two cases pass on 3.15 and three on 3.10, two are a concern on 3.15 and one on 3.10, and six
  are above 1.05 on both.
- Under `cProfile` on 3.15, the extra time in a coloured place is the place color laid again by `with_base_color`: 3
  calls per message instead of 2 for `%r`, and 7 instead of 2 for a description node, which also spends time in
  `_usage_colors`. `Hr` adds two lays and six theme slot reads. In the tag-and-span cases, the root one included, the
  one-pass `colorize` opens a `_color_scope` for the default color and for each tag and span, and reads the open color
  from the theme before each piece of text.

## Unit 7, Documents

- **Code:** `399f510`.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22, on mains power.
- **How:** three absolute runs per interpreter, then five paired rounds of `--repeat 15` over `421ff71`, `5b6e908`
  (this unit's base) and the head, set up as in unit 6. Every run was pinned to CPU 4 with the four variables unset;
  the wait for CPUs 4 and 5 to go idle timed out before 2 of the 36 runs. A browser held a full core throughout and sat
  on CPU 4 or 5 just before 19 of the 36 runs. Another project's test suite was running when the unit was dispatched
  and had ended before the first run. In the paired rounds, `421ff71` itself measures up to 14.0% above the top of its
  band on 3.15 and up to 19.4% on 3.10 (medians of five), so the gate is the paired ratio.

Median of three is the absolute runs' median in milliseconds. A ratio is the median of the five per-round ratios of the
two trees' medians. The gate is on the head against `5b6e908`, for the two workloads that reach `yuio/doc.py`:
`markdown` and `help_screen`. Under `cProfile`, no other workload calls into it.

| Interpreter | Workload | Median of three | Baseline band | Head / `5b6e908` | Head / `421ff71` | Band width | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 3.15 | highlight | 37.55 | 35.10–38.39 | 1.028 | 1.012 | 9.4% | no `doc.py`, see below |
| 3.15 | markdown | 3.68 | 3.40–3.60 | 0.935 | 0.971 | 5.9% | pass |
| 3.15 | messages | 146.03 | 153.24–162.87 | 0.982 | 0.842 | 6.3% | no `doc.py` |
| 3.15 | choice | 305.55 | 254.42–267.95 | 0.967 | 0.999 | 5.3% | no `doc.py` |
| 3.15 | tasks | 302.49 | 247.77–261.50 | 0.997 | 1.006 | 5.5% | no `doc.py` |
| 3.15 | help_screen | 74.51 | 60.82–63.82 | 0.994 | 0.987 | 4.9% | pass |
| 3.10 | highlight | 51.42 | 45.02–46.62 | 0.999 | 1.013 | 3.6% | no `doc.py` |
| 3.10 | markdown | 7.11 | 5.84–6.00 | 0.929 | 0.994 | 2.7% | pass |
| 3.10 | messages | 270.45 | 257.73–266.71 | 0.992 | 0.903 | 3.5% | no `doc.py` |
| 3.10 | choice | 573.24 | 469.30–481.08 | 0.976 | 0.940 | 2.5% | no `doc.py` |
| 3.10 | tasks | 516.66 | 435.29–446.28 | 0.981 | 0.979 | 2.5% | no `doc.py` |
| 3.10 | help_screen | 121.98 | 99.55–101.43 | 0.911 | 1.001 | 1.9% | pass |

- The unit passes on both interpreters. The 3.10 `help_screen` ratio leans on two slow `5b6e908` rounds, 137.48 and
  147.26 ms; against `421ff71`, the head is at 1.001 there.
- `highlight` on 3.15 is at 1.028, which would be a concern, but it runs no `doc.py`. Under `cProfile`, its calls are the
  same at both trees, apart from compiling the larger default rule set: 113 more calls, and
  `DefaultTheme()._compiled()` takes 56.1 µs instead of 50.9 on 3.15 (76.2 instead of 69.7 on 3.10), under 0.02% of a
  run. In a focused timing of five alternating rounds of 25 calls, it is at 1.022 by median and 1.011 by minimum on 3.15,
  and 0.989 and 0.984 on 3.10.
- Cumulatively, not gated, every ratio is inside its band width. `markdown`, which unit 6 left above its band width at
  1.067 and 1.036, is now at 0.971 and 0.994.

### A document in a coloured place

Reported, not gated. The `markdown` workload's text, formatted by `yuio.doc.Formatter` on a true-colour
`ReprContext.make_dummy` context at the root and inside `ctx.scopes(Color.FORE_RED)`, best of 7 × 40 calls. Five rounds
alternated `5b6e908` and the head, pinned and checked as above. Times are medians of five in µs; a ratio is the median of
the five per-round ratios.

| Case | 3.15 `5b6e908` | 3.15 head | 3.15 ratio | 3.10 `5b6e908` | 3.10 head | 3.10 ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| document at the root | 2262.6 | 2145.2 | 1.001 | 4146.1 | 3822.5 | 0.950 |
| document in a tint | 2417.5 | 2468.7 | 0.996 | 4234.3 | 4100.3 | 0.960 |

Both cases pass in the gate's words. The tint adds 13.2% over the root at the head on 3.15 and 10.4% on 3.10, against
11.7% and 4.7% at `5b6e908`.

## Unit 8, Command line, app and parsing

- **Code:** `d3a25ff`.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22, on mains power.
- **How:** three absolute runs per interpreter, then five paired rounds of `--repeat 15` over `421ff71`, `43aacd7`
  (this unit's base) and the head, set up as in unit 6. Every run was pinned to CPU 4 with the four variables unset, and
  each started once CPUs 4 and 5 had been idle for a second (no wait timed out). A browser held a full core throughout
  and sat on CPU 4 or 5 just before 10 of the 36 runs; no other project's job ran. The session was quiet, each tree's
  five medians spreading at most 6.1%, yet `421ff71` measures up to 5.0% above the top of its band on 3.15 and 6.5% on
  3.10, so the gate is the paired ratio.

Median of three is the absolute runs' median in milliseconds. A ratio is the median of the five per-round ratios of the
two trees' medians. The gate is on the head against `43aacd7` for `help_screen`, the one workload that reaches this
unit's code: under `cProfile`, no other workload calls into `yuio/cli.py`, `yuio/app.py` or `yuio/parse.py`'s
`_PathRenderer` and `_CodeRenderer`.

| Interpreter | Workload | Median of three | Baseline band | Head / `43aacd7` | Head / `421ff71` | Band width | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 3.15 | highlight | 36.37 | 35.10–38.39 | 0.978 | 0.991 | 9.4% | no `cli.py` |
| 3.15 | markdown | 3.61 | 3.40–3.60 | 0.994 | 0.972 | 5.9% | no `cli.py` |
| 3.15 | messages | 140.80 | 153.24–162.87 | 0.995 | 0.838 | 6.3% | no `cli.py` |
| 3.15 | choice | 275.47 | 254.42–267.95 | 0.985 | 0.993 | 5.3% | no `cli.py` |
| 3.15 | tasks | 269.68 | 247.77–261.50 | 0.996 | 0.985 | 5.5% | no `cli.py` |
| 3.15 | help_screen | 68.58 | 60.82–63.82 | 1.040 | 1.019 | 4.9% | concern |
| 3.10 | highlight | 48.46 | 45.02–46.62 | 0.974 | 0.989 | 3.6% | no `cli.py` |
| 3.10 | markdown | 6.27 | 5.84–6.00 | 1.016 | 1.000 | 2.7% | no `cli.py` |
| 3.10 | messages | 256.74 | 257.73–266.71 | 1.006 | 0.899 | 3.5% | no `cli.py` |
| 3.10 | choice | 517.50 | 469.30–481.08 | 1.001 | 1.010 | 2.5% | no `cli.py` |
| 3.10 | tasks | 463.85 | 435.29–446.28 | 1.006 | 1.003 | 2.5% | no `cli.py` |
| 3.10 | help_screen | 117.95 | 99.55–101.43 | 1.062 | 1.053 | 1.9% | above 1.05 |

- The unit does not pass. `help_screen` is above 1.05 on 3.10: its per-round ratios are 1.041 to 1.072, four of five
  above 1.05. On 3.15 it is a concern, at 1.018 to 1.053 per round. No other workload's ratio is above 1.016.
- Cumulatively, not gated, `help_screen` on 3.10 is the one ratio above its band width, 1.053 against 1.9%; `43aacd7`
  is at 0.991 there.
- Where the time goes, for one render of the 17-option help screen: the formatter alone, best of 7 in five alternating
  rounds, is at 1.074 on 3.15 and 1.064 on 3.10, 177 and 308 µs more. In the head, 38 of the 65 `ReprContext.str` calls
  lay a scope's colour over their result, where all 65 returned early at `43aacd7`: 29 lay `hl[syntax=sh-usage]`'s
  default foreground and 9 the dim of `cli-help tail`. Each lay walks the string's colours and, since the result
  already carries the colour, returns it unchanged, about 3 µs on 3.15 and 5 µs on 3.10. Scope opens go from 77 to 208,
  at 0.3–0.6 µs each on 3.15 and 0.8–1.1 µs on 3.10, and 18 `_UsageColors.read` calls are new, at 2.1–2.3 µs and
  5.0–5.1 µs. The 78 colour path lookups per render are gone.
- The gate is recorded as not passed. The maintainer decides.

### Unit 8 review loop

- **Code:** `3cfef13`. It opens `hl` for alias flags only when an option has one, and reads `prog` and `metavar` only
  in the usage line. Per render: scope opens 208 → 197, `ctx.get_color` 185 → 139. Output is identical to `8aeba97`.
- **How:** five paired rounds of `--repeat 15` over `43aacd7`, `8aeba97` and `3cfef13`, set up as above, every run
  pinned to CPU 4 after an idle wait (none timed out); a browser held one core and sat on CPU 4 or 5 before 8 of the 30
  runs. A focused timing of the help formatter alone (best of 7, five rounds, the same three trees) backs it.

| Interpreter | `help_screen`, `3cfef13`, median of five | `3cfef13` / `43aacd7` | `8aeba97` / `43aacd7` | `3cfef13` / `8aeba97` | Formatter alone, `3cfef13` / `8aeba97` |
| --- | --- | ---: | ---: | ---: | ---: |
| 3.15 | 68.48 ms | 1.043 | 1.073 | 0.990 | 0.988 |
| 3.10 | 112.92 ms | 1.043 | 1.046 | 0.997 | 0.996 |

- The fix saves about 1% on 3.15 and less on 3.10, near the noise. The two sessions disagree by more than that: the
  same code as `8aeba97` measured 1.040 and 1.062 against `43aacd7` in the unit's session, and 1.073 and 1.046 here.
  So the move from "above 1.05" on 3.10 to the concern band comes from the session, not from the fix. In this session
  `help_screen` is above the 1.02 line on both interpreters; the rest is the hook contract (description nodes laid
  inside `hl`, per-hook scopes). The verdict needs the absolute run on an idle machine.
- No other workload reaches the changed code; their own-cost ratios are 0.978–1.028, the highest being `markdown` on
  3.10, whose code `3cfef13` does not touch.

## Unit 9, Widgets

- **Code:** `151028e`.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22, on mains power.
- **How:** three absolute runs per interpreter, then five paired rounds of `--repeat 15` over `421ff71`, `c8009d6`
  (this unit's base) and the head, set up as in unit 6. Every run was pinned to CPU 4 with the four variables unset,
  after a wait for CPUs 4 and 5 to go idle; it timed out once, before round 1's 3.15 `421ff71` run, which followed
  another project's test suite. A browser held a full core throughout and sat on CPU 4 or 5 just before 14 of the 30
  paired runs. `421ff71` itself measures up to 18.0% above the top of its band on 3.15 and 14.5% on 3.10, so the gate is
  the paired ratio. The first absolute runs on 3.10 were disturbed, one run up to 41% slower than another, so the table
  gives a re-take on an idle machine.
- **Script:** the head's own `scripts/bench_theme` stops at `choice`. Its output check strips escape sequences, and the
  head now skips the blank cells of plain option text with a column move (`\e[<n>G`), so the checked text reads
  `option59 [note]`. On an emulated screen, `choice` and `tasks` draw the same cells at all three trees. Every run here
  used each tree's own script with that check reading a column move as one space; the timed code is unchanged.

Median of three is the absolute runs' median in milliseconds. A ratio is the median of the five per-round ratios of the
two trees' medians. The gate is on the head against `c8009d6` for `choice` and `tasks`, the workloads that reach
`yuio/widget.py`: under `cProfile`, no other workload calls into it.

| Interpreter | Workload | Median of three | Baseline band | Head / `c8009d6` | Head / `421ff71` | Band width | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 3.15 | highlight | 37.49 | 35.10–38.39 | 1.020 | 1.006 | 9.4% | no `widget.py` |
| 3.15 | markdown | 3.72 | 3.40–3.60 | 1.055 | 0.995 | 5.9% | no `widget.py`, see below |
| 3.15 | messages | 143.79 | 153.24–162.87 | 0.985 | 0.837 | 6.3% | no `widget.py` |
| 3.15 | choice | 197.19 | 254.42–267.95 | 0.721 | 0.722 | 5.3% | pass |
| 3.15 | tasks | 210.01 | 247.77–261.50 | 0.756 | 0.731 | 5.5% | pass |
| 3.15 | help_screen | 69.48 | 60.82–63.82 | 1.010 | 0.996 | 4.9% | no `widget.py` |
| 3.10 | highlight | 49.47 | 45.02–46.62 | 1.015 | 1.008 | 3.6% | no `widget.py` |
| 3.10 | markdown | 6.54 | 5.84–6.00 | 1.048 | 1.025 | 2.7% | no `widget.py`, see below |
| 3.10 | messages | 257.67 | 257.73–266.71 | 1.058 | 0.905 | 3.5% | no `widget.py`, see below |
| 3.10 | choice | 387.79 | 469.30–481.08 | 0.767 | 0.740 | 2.5% | pass |
| 3.10 | tasks | 343.26 | 435.29–446.28 | 0.735 | 0.717 | 2.5% | pass |
| 3.10 | help_screen | 117.22 | 99.55–101.43 | 1.024 | 1.044 | 1.9% | no `widget.py`, see below |

- The unit passes on both interpreters. `choice` is 27.9% faster on 3.15 and 23.3% on 3.10, `tasks` 24.4% and 26.5%;
  every per-round ratio of the two is 0.68–0.83. Per frame, the same on both interpreters, `choice` writes 480 times
  instead of 600 and opens 123 scopes and reads 240 slots where it made 540 colour path lookups and 543 colour overlays;
  `tasks` writes 50 times instead of 115, opens 20 scopes, reads 50 slots and makes 15 colour overlays instead of 56.
- `choice` emits 2,684 bytes per call instead of 2,663, and `tasks` 340 at both. In `choice`, the plain option text is
  written `\e[m` where `c8009d6` wrote `\e[;39m`, so its blank cells now match the empty canvas.
- The other workloads compile the larger `DefaultTheme`, 223 rules instead of 126, once per timed call (`help_screen`
  excepted): 74 µs instead of 55 on 3.15 and 100 instead of 76 on 3.10, about 0.5% of a `markdown` call. Their paired
  ratios above 1.02 swing widely between rounds, `markdown` on 3.10 from 0.957 to 1.206. A focused timing, best of 7 ×
  10 calls in five alternating rounds, puts them at 0.980 and 1.019 (`markdown`), 1.016 (`messages` on 3.10) and 1.021
  (`help_screen` on 3.10, whose calls are the same at both trees).
- Cumulatively, not gated: `help_screen` on 3.10 is the one ratio above its band width, 1.044 against 1.9%; `c8009d6`
  is at 1.009 there in this session.

### Unit 9 review loop

- **Script:** `8e373c1` makes `choice` draw inside the scope a real run opens; it still draws the `Choice` alone,
  without the inline help bar a run adds to each frame. It lays out and draws its 100 frames inside one `widget`
  scope, opened around the loop as `Widget.run` opens it once per run, so every frame draws inside it. Its output is
  byte-identical to `c8009d6`'s (2,663 bytes per call), and the script's own check passes on both interpreters;
  without the scope the check fails as before. `tasks` is unchanged: `yuio.io` draws the live task tree with no scope
  open, as the workload does. The other workloads do not draw through a `RenderContext`. From this unit on, the
  `choice` numbers include that scope and what a run draws inside it: plain option text in the default foreground
  (`\e[;39m`), whose code `write` builds for each plain write.
- **How:** the library code is `c37e615`'s on the `before` side; the `after` side ran in the worktree, which already
  held `5301b88`'s three-line change to `Task._format_task_comment`, whose changed lines no workload reaches: `tasks`
  draws its tasks without a comment, so the method returns before them. Five paired rounds of `--repeat 15`,
  `c37e615`'s script with its check reading a column move as a space (`before`) against `8e373c1`'s script (`after`),
  side order alternating, then three absolute runs of `after` per interpreter; every run pinned to CPU 4 with the four
  variables unset. CPUs 4 and 5 were not idle before 24 of the 26 runs (a browser held more than a core; each run
  waited 30 s, then started). A focused timing backs it: both forms of `choice` in one process on the same library,
  ten rounds, order alternating, best of 7 each, pinned to CPU 4.

| Interpreter | `choice`, paired after / before | Its rounds | Other workloads' paired medians | Focused, after / before | Its rounds |
| --- | ---: | --- | --- | ---: | --- |
| 3.15 | 0.962 | 0.861–1.164 | 0.917–1.049 | 1.010 | 0.974–1.085 |
| 3.10 | 1.007 | 0.974–1.200 | 0.996–1.054 | 1.048 | 0.959–1.090 |

- The paired run cannot resolve the change: workloads it does not touch moved as much, with single rounds from 0.73 to
  1.72. The focused timing puts drawing inside `widget` at about 1% more on 3.15 and 5% more on 3.10. The time goes to
  `write`, which builds the default foreground's escape code (`Color.as_code`) for each plain write, where it built the
  plain reset before. Against `c8009d6`'s paired 0.721 and 0.767, that leaves `choice` near 0.73 and 0.80.
- This session's absolute runs are not comparable with the bands: `highlight`, `markdown`, `messages` and
  `help_screen`, which the change does not touch, measured 10% to 38% above theirs (`highlight` on 3.15 at 47.09 ms,
  22.7% above). The raw files are kept with the review log.

## Unit 10, Messages, Logging and Tasks

- **Code:** `c8e153d`; the per-call probes again at `5939cb9`.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22, on mains power.
- **How:** three absolute runs per interpreter, then five paired rounds of `--repeat 15` over `421ff71`, `96e76d3`
  (this unit's base) and the head, set up as in unit 6, each tree running its own `scripts/bench_theme` unwrapped (its
  check passes at all three trees on both interpreters). Then a per-call probe of the message path, five rounds of
  `96e76d3` then the head per interpreter. Every run was pinned to CPU 4 with the four variables unset, after a wait for
  CPUs 4 and 5 to go idle (1–79 s, none timed out); no other project's job ran. A browser held a full core throughout
  and sat on CPU 4 or 5 just before 13 of the 56 runs. `421ff71` measures up to 4.1% above the top of its band on 3.15
  and 7.0% on 3.10, so the gate is the paired ratio.

Median of three is the absolute runs' median in milliseconds. A ratio is the median of the five per-round ratios of the
two trees' medians. The gate is on the head against `96e76d3` for `help_screen`, the one workload that reaches this
unit's code (20 `raw` calls with no tag per timed call): under `cProfile`, no other workload calls into the message
path of `yuio/io.py` or `yuio/cli.py`'s `_as_message`.

| Interpreter | Workload | Median of three | Baseline band | Head / `96e76d3` | Head / `421ff71` | Band width | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 3.15 | highlight | 35.65 | 35.10–38.39 | 1.005 | 0.974 | 9.4% | not reached |
| 3.15 | markdown | 3.60 | 3.40–3.60 | 0.992 | 0.989 | 5.9% | not reached |
| 3.15 | messages | 137.65 | 153.24–162.87 | 1.000 | 0.842 | 6.3% | not reached |
| 3.15 | choice | 195.28 | 254.42–267.95 | 0.991 | 0.720 | 5.3% | not reached |
| 3.15 | tasks | 202.04 | 247.77–261.50 | 0.992 | 0.740 | 5.5% | not reached |
| 3.15 | help_screen | 67.35 | 60.82–63.82 | 1.005 | 1.014 | 4.9% | pass |
| 3.10 | highlight | 47.74 | 45.02–46.62 | 1.000 | 1.011 | 3.6% | not reached |
| 3.10 | markdown | 6.30 | 5.84–6.00 | 1.011 | 1.014 | 2.7% | not reached |
| 3.10 | messages | 247.84 | 257.73–266.71 | 1.016 | 0.901 | 3.5% | not reached |
| 3.10 | choice | 381.44 | 469.30–481.08 | 1.008 | 0.775 | 2.5% | not reached |
| 3.10 | tasks | 336.72 | 435.29–446.28 | 1.016 | 0.721 | 2.5% | not reached |
| 3.10 | help_screen | 111.73 | 99.55–101.43 | 1.009 | 1.026 | 1.9% | pass |

- The workloads pass on both interpreters. `help_screen`'s per-round ratios are 0.981–1.064 on 3.15 and 0.991–1.042
  on 3.10; no other workload's own-cost ratio is above 1.016.
- Cumulatively, not gated: `help_screen` on 3.10 is the one ratio above its band width, 1.026 against 1.9%; `96e76d3`
  is at 1.017 there in this session.

### Per-call probes

Each probe sends one message to a `MessageChannel` subclass whose `_print` does nothing, with `width=100`,
`DefaultTheme()` and a true-colour `InteractiveTerm` over a `StringIO`. The channel is also the stderr channel of an
installed `_IoState`, whose task display runs no background updates. `log` formats an info record with one argument,
`pane` sends `step %s` through an undisplayed `LogTask`'s channel, and `heading` is level 1, marker included. The
probes' output is byte-identical at both trees on both interpreters. Times are medians of five best-of-five `timeit`
runs of 2000 calls, in µs per call; a ratio is the median of the five per-round ratios.

| Interpreter | Probe | `96e76d3` | Head | Ratio | Per-round range |
| --- | --- | ---: | ---: | ---: | --- |
| 3.15 | plain | 41.96 | 43.16 | 1.011 | 0.991–1.053 |
| 3.15 | tag | 102.32 | 104.24 | 1.019 | 0.989–1.037 |
| 3.15 | repr | 111.46 | 111.81 | 0.996 | 0.892–1.028 |
| 3.15 | heading | 58.74 | 60.43 | 1.027 | 0.885–1.048 |
| 3.15 | log | 127.08 | 117.92 | 0.928 | 0.863–1.404 |
| 3.15 | pane | 100.52 | 106.46 | 1.065 | 1.012–1.625 |
| 3.10 | plain | 76.54 | 76.23 | 0.996 | 0.959–1.009 |
| 3.10 | tag | 176.50 | 171.42 | 0.992 | 0.865–1.023 |
| 3.10 | repr | 207.22 | 199.64 | 0.963 | 0.871–1.034 |
| 3.10 | heading | 101.69 | 101.67 | 0.992 | 0.844–1.100 |
| 3.10 | log | 212.76 | 210.28 | 0.983 | 0.936–1.038 |
| 3.10 | pane | 164.33 | 178.16 | 1.083 | 0.915–1.114 |

- At `c8e153d`, five probes pass on both interpreters, up to 1.05. `log` is 7.2% faster on 3.15.
- `pane` is above 1.05 on both interpreters: 1.065 on 3.15 and 1.083 on 3.10, about 6 and 14 µs more per message. On
  3.15, round 1 (1.625) followed the browser on CPU 4; the other four rounds are 1.012–1.121.
- Where the time goes, per `pane` message under `cProfile` on 3.15 (3.10 is alike). The message now renders inside
  `task pane`, whose colour is not empty, so the lays in the three `ReprContext.str` calls walk the message's colours
  where they returned at once. `_with_base_color_owned` takes 15.2 µs of own time instead of 6.6, with 9 colour
  overlays instead of 3. Each message builds a second `ReprContext` at `task pane`, which takes `make_repr_context`
  from 12.8 to 18.8 µs cumulative. Scope opens go from 2 to 3: `msg[tag=info]` opens twice, for the marker and around
  the body, where `96e76d3` laid `msg/text:info` once. Slot reads go from 4 to 7 and `Color.__or__` calls from 14 to
  17. `raw` delegating to `_raw_in_scope` adds about 4 µs of own time. Against that, 2 of the 3 colour path lookups and both
  `get_msg_decoration` reads are gone, about 10 µs of own time with their helpers.

### Probes after the pane saving

`5939cb9` lays the colour of a channel's own scopes only under the newline and the traceback that `_raw_in_scope` appends,
and no longer walks the whole message to lay it: `ctx.str` at those scopes already lays it under the body. Per `pane`
message under `cProfile`, `with_base_color` calls go from 2 to 1 and colour overlays from 17 to 12 (14 at `96e76d3`).
The output is unchanged. The probes were taken again as above, five rounds of `96e76d3` then `5939cb9` per
interpreter. This session was busier: the browser used 115–136% of a core and sat on CPU 4 or 5 just before 7 of the
20 runs, and one idle wait timed out, before round 5's 3.15 `96e76d3` run. `96e76d3`'s times sit 7–15% above its
first session's.

| Interpreter | Probe | `96e76d3` | `5939cb9` | Ratio | Per-round range |
| --- | --- | ---: | ---: | ---: | --- |
| 3.15 | plain | 48.44 | 47.45 | 0.965 | 0.885–1.007 |
| 3.15 | tag | 113.69 | 114.09 | 1.017 | 0.976–1.026 |
| 3.15 | repr | 125.17 | 124.99 | 1.007 | 0.899–1.133 |
| 3.15 | heading | 65.81 | 67.00 | 1.037 | 0.912–1.124 |
| 3.15 | log | 140.11 | 131.59 | 0.949 | 0.844–0.998 |
| 3.15 | pane | 111.36 | 107.72 | 0.967 | 0.820–1.075 |
| 3.10 | plain | 85.19 | 85.34 | 1.005 | 0.989–1.105 |
| 3.10 | tag | 190.10 | 185.49 | 0.982 | 0.803–1.106 |
| 3.10 | repr | 221.46 | 220.77 | 1.012 | 0.962–1.030 |
| 3.10 | heading | 113.64 | 111.88 | 0.988 | 0.920–1.003 |
| 3.10 | log | 231.10 | 226.59 | 0.971 | 0.961–0.991 |
| 3.10 | pane | 180.90 | 174.16 | 0.967 | 0.947–1.021 |

- At `5939cb9`, every probe passes on both interpreters; the highest ratio is 1.037, `heading` on 3.15. `pane` is at
  0.967 on both, down from 1.065 and 1.083 at `c8e153d`. Its other new costs remain: the lays at `task pane`, the
  second `ReprContext`, and the extra scope opens and slot reads. The walk the saving removed and the colour path
  lookups that are gone outweigh them.
- The workloads were not taken again. `help_screen` prints at the root, where the channel's colour is `Color.NONE`, so
  the walk the saving removes returned at once there.

## At the end of the work

- **Commit:** `511bb2f`, the head of unit 11. The commit that adds this section changes only this file.
- **CPU and interpreters:** as above, Python 3.15.2 and Python 3.10.22, on mains power.
- **How:** three absolute runs per interpreter as "How these numbers were taken" says, then five paired rounds of
  `--repeat 15` over `421ff71`, `4a9df6c` (this unit's base) and the head, set up as in unit 6, each tree running its own
  `scripts/bench_theme` (its check passes at all three trees on both interpreters). Every run was pinned to CPU 4 with
  the four variables unset, after a wait for CPUs 4 and 5 to go idle (1–68 s, none timed out). A browser held a full
  core throughout and sat on CPU 4 or 5 just before 4 of the 6 absolute runs and 8 of the 30 paired runs. Another
  project's test run was seen before round 1's 3.15 `4a9df6c` run and ended 19 s later, before that run started; it
  may have overlapped the run before it.

A workload counts as slower when the median of its three runs is above the top of its baseline band. Times are in
milliseconds, in the same form as the baseline.

### Python 3.15.2 at the end

| Workload | Run 1 | Run 2 | Run 3 | Median | Baseline band | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| highlight | 35.78 (33.56–37.27) | 36.35 (34.21–38.52) | 38.12 (36.31–38.75) | 36.35 | 35.10–38.39 | inside |
| markdown | 3.56 (3.49–4.01) | 3.76 (3.66–4.38) | 3.64 (3.57–4.17) | 3.64 | 3.40–3.60 | above the band (+1.1%) |
| messages | 134.50 (131.96–140.55) | 137.22 (135.08–146.69) | 129.22 (127.61–133.03) | 134.50 | 153.24–162.87 | below the band |
| choice | 194.43 (189.28–199.32) | 213.40 (199.18–254.44) | 196.72 (184.06–205.70) | 196.72 | 254.42–267.95 | below the band |
| tasks | 204.12 (198.94–226.65) | 210.23 (204.27–225.01) | 206.12 (202.75–212.53) | 206.12 | 247.77–261.50 | below the band |
| help_screen | 69.96 (68.41–74.24) | 68.30 (67.44–70.29) | 66.59 (65.88–67.83) | 68.30 | 60.82–63.82 | above the band (+7.0%) |
| import yuio.theme | 5.767 | 5.699 | 5.605 | 5.699 | — | reported |
| import yuio.theme (gc off) | 3.774 | 3.872 | 3.714 | 3.774 | — | reported |

### Python 3.10.22 at the end

| Workload | Run 1 | Run 2 | Run 3 | Median | Baseline band | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| highlight | 48.73 (46.42–59.43) | 49.21 (47.05–51.02) | 49.32 (46.22–53.43) | 49.21 | 45.02–46.62 | above the band (+5.6%) |
| markdown | 7.54 (7.34–8.09) | 6.18 (5.99–6.73) | 6.49 (6.13–6.88) | 6.49 | 5.84–6.00 | above the band (+8.2%) |
| messages | 279.46 (261.91–296.49) | 241.83 (234.95–248.29) | 253.41 (239.71–261.60) | 253.41 | 257.73–266.71 | below the band |
| choice | 428.34 (419.49–453.78) | 387.68 (376.44–405.35) | 383.24 (361.40–392.60) | 387.68 | 469.30–481.08 | below the band |
| tasks | 374.22 (364.88–378.73) | 339.96 (329.04–422.66) | 337.02 (318.30–345.31) | 339.96 | 435.29–446.28 | below the band |
| help_screen | 131.66 (127.03–217.04) | 108.87 (107.84–112.42) | 115.50 (111.55–116.78) | 115.50 | 99.55–101.43 | above the band (+13.9%) |
| import yuio.theme | 6.352 | 4.883 | 4.828 | 4.883 | — | reported |
| import yuio.theme (gc off) | 4.544 | 4.131 | 3.978 | 4.131 | — | reported |

### Paired with `4a9df6c` and `421ff71`

A ratio is the median of the five per-round ratios of the two trees' medians. Every workload runs code this unit
changed, so each is judged on the head against `4a9df6c`: up to 1.02 passes. The ratio against `421ff71` is the
cumulative cost of the work, not a gate.

| Interpreter | Workload | Head / `4a9df6c` | Head / `421ff71` | Band width | Verdict |
| --- | --- | ---: | ---: | ---: | --- |
| 3.15 | highlight | 0.983 | 0.986 | 9.4% | pass |
| 3.15 | markdown | 0.995 | 0.972 | 5.9% | pass |
| 3.15 | messages | 0.864 | 0.782 | 6.3% | pass |
| 3.15 | choice | 0.928 | 0.691 | 5.3% | pass |
| 3.15 | tasks | 0.959 | 0.740 | 5.5% | pass |
| 3.15 | help_screen | 0.970 | 0.919 | 4.9% | pass |
| 3.10 | highlight | 0.985 | 1.037 | 3.6% | pass |
| 3.10 | markdown | 0.998 | 0.997 | 2.7% | pass |
| 3.10 | messages | 0.971 | 0.845 | 3.5% | pass |
| 3.10 | choice | 0.966 | 0.694 | 2.5% | pass |
| 3.10 | tasks | 0.971 | 0.684 | 2.5% | pass |
| 3.10 | help_screen | 0.996 | 0.880 | 1.9% | pass |

- This unit's own cost passes on both interpreters: no ratio against `4a9df6c` is above 0.998. `messages` is 13.6%
  faster on 3.15 and 2.9% on 3.10.
- The absolute runs and the paired ratios disagree. By the absolute rule, `markdown` and `help_screen` on 3.15 and
  `highlight`, `markdown` and `help_screen` on 3.10 are slower, 1.1% to 13.9% above their bands. Their ratios against
  `4a9df6c` are 0.970 to 0.998, and in the paired rounds `421ff71` itself sits above the top of the same bands: by 3.1%
  and 12.4% on 3.15, and by 0.9%, 5.7% and 24.1% on 3.10.
- `highlight` on 3.10 is above its band, but its ratio against `4a9df6c` is 0.985, so Task 11.1's read through the
  context's own `get_color` stays. Its per-round ratios are 0.841 to 1.019; the two lowest come from `4a9df6c` runs 13%
  and 19% slower than the median of that tree's other three, and the other three rounds are 0.985 to 1.019.
- Cumulatively, no ratio is above 1.05. `highlight` on 3.10 is the one above its band width, 1.037 against 3.6%: each
  tree highlights its own `yuio/hl.py`, 2.1% longer at the head than at `421ff71` (59,526 bytes against 58,300), and
  `4a9df6c` is at 1.055 there in this session. `help_screen` on 3.10, which units 8 to 10 left above its band width, is
  at 0.880.
