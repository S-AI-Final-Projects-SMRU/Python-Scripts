# R35-T006 evidence: No Screensaver behaviour tests

- Run: baseline, before noscreensaver.py was edited
- Command: `python3 work/R35-T006/check.py --baseline`
- Date (UTC): 2026-12-12 15:30:59
- Tests run: 7, passed: 7, failures: 0, errors: 0 -> **PASS**

## What was run

| item | value |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39 |
| pyautogui | not needed: replaced by a recording fake |
| test file sha256 (same before and after = same tests) | `c8d4252de89cb14d65e6fd6446471cfa715da1e37429a3e1f017c7dadd22cad3` |
| noscreensaver.py sha256 (the code under test) | `f348acbe0082465785d455dd028d7af0f861369f95f9473cfb538cd3cf90314b` |
| behaviour fingerprint (sha256 of every trace below) | `40dfc9239bb7cd79` |

## Preconditions and the source lines that set each one up

| precondition | source line(s) | code |
|---|---|---|
| pyautogui is the only outside module (faked in the tests) | noscreensaver.py:L1 | `import pyautogui` |
| the loop has no exit: only Ctrl+C stops it | noscreensaver.py:L4 | `while 1>0:` |
| each step first waits 40 seconds | noscreensaver.py:L6 | `pyautogui.sleep(40)` |
| then clicks once at x=50, y=400 | noscreensaver.py:L9 | `pyautogui.click(50,400)` |

## Inputs (fixtures) and expected results, written by hand

- **smallest**: Ctrl+C during wait 1 -> expected calls `[('sleep', 40)]`
- **ordinary**: 3 full steps, Ctrl+C during wait 4 -> expected calls `[('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40)]`
- both: nothing printed, no error output, no file created, stopped by Ctrl+C

## Every run of the script (recorded pyautogui calls)

| test | input | run as | outcome | calls |
|---|---|---|---|---|
| imported | Ctrl+C during wait 2 | `noscreensaver` | stopped by Ctrl+C | `sleep 40, click 50 400, sleep 40` |
| 100 steps | Ctrl+C during wait 101 | `__main__` | stopped by Ctrl+C | `100 x [sleep 40, click 50 400], sleep 40` |
| repeat | Ctrl+C during wait 4 | `__main__` | stopped by Ctrl+C | `3 x [sleep 40, click 50 400], sleep 40` |
| repeat | Ctrl+C during wait 4 | `__main__` | stopped by Ctrl+C | `3 x [sleep 40, click 50 400], sleep 40` |
| order | Ctrl+C during wait 2 | `__main__` | stopped by Ctrl+C | `sleep 40, click 50 400, sleep 40` |
| ordinary input | Ctrl+C during wait 4 | `__main__` | stopped by Ctrl+C | `3 x [sleep 40, click 50 400], sleep 40` |
| smallest input | Ctrl+C during wait 1 | `__main__` | stopped by Ctrl+C | `sleep 40` |

## Expected vs actual

| check | input | expected | actual | result |
|---|---|---|---|---|
| imported as a module: outcome and calls | `Ctrl+C during wait 2` | `('stopped by Ctrl+C', [('sleep', 40), ('click', 50, 400), ('sleep', 40)])` | `('stopped by Ctrl+C', [('sleep', 40), ('click', 50, 400), ('sleep', 40)])` | PASS |
| 100 steps then Ctrl+C: outcome | `Ctrl+C during wait 101` | `stopped by Ctrl+C` | `stopped by Ctrl+C` | PASS |
| 100 steps then Ctrl+C: calls | `Ctrl+C during wait 101` | `100 x [sleep 40, click 50 400], sleep 40` | `100 x [sleep 40, click 50 400], sleep 40` | PASS |
| ordinary input twice: identical | `Ctrl+C during wait 4` | `{'outcome': 'stopped by Ctrl+C', 'calls': [('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40)], 'printed': '', 'errors printed': '', 'files created': []}` | `{'outcome': 'stopped by Ctrl+C', 'calls': [('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40)], 'printed': '', 'errors printed': '', 'files created': []}` | PASS |
| first step: wait, then click, then the next wait | `Ctrl+C during wait 2` | `[('sleep', 40), ('click', 50, 400), ('sleep', 40)]` | `[('sleep', 40), ('click', 50, 400), ('sleep', 40)]` | PASS |
| ordinary input: outcome | `Ctrl+C during wait 4` | `stopped by Ctrl+C` | `stopped by Ctrl+C` | PASS |
| ordinary input: calls | `Ctrl+C during wait 4` | `[('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40)]` | `[('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40), ('click', 50, 400), ('sleep', 40)]` | PASS |
| ordinary input: printed | `Ctrl+C during wait 4` | `` | `` | PASS |
| ordinary input: errors printed | `Ctrl+C during wait 4` | `` | `` | PASS |
| ordinary input: files created | `Ctrl+C during wait 4` | `[]` | `[]` | PASS |
| smallest input: outcome | `Ctrl+C during wait 1` | `stopped by Ctrl+C` | `stopped by Ctrl+C` | PASS |
| smallest input: calls | `Ctrl+C during wait 1` | `[('sleep', 40)]` | `[('sleep', 40)]` | PASS |
| smallest input: printed | `Ctrl+C during wait 1` | `` | `` | PASS |
| smallest input: errors printed | `Ctrl+C during wait 1` | `` | `` | PASS |
| smallest input: files created | `Ctrl+C during wait 1` | `[]` | `[]` | PASS |
| precondition: pyautogui is the only outside module (faked in the tests) | `['import pyautogui']` | `1` | `1` | PASS |
| precondition: the loop has no exit: only Ctrl+C stops it | `['while 1>0:']` | `1` | `1` | PASS |
| precondition: each step first waits 40 seconds | `['pyautogui.sleep(40)', 'WAIT_SECONDS = 40']` | `1` | `1` | PASS |
| precondition: then clicks once at x=50, y=400 | `['pyautogui.click(50,400)', 'CLICK_POSITION = (50, 400)']` | `1` | `1` | PASS |

## unittest output

```
test_importing_it_also_starts_the_loop (NoScreensaverTest.ContractTests.test_importing_it_also_starts_the_loop) ... ok
test_it_never_stops_by_itself (NoScreensaverTest.ContractTests.test_it_never_stops_by_itself) ... ok
test_the_same_input_gives_the_same_trace_every_time (NoScreensaverTest.ContractTests.test_the_same_input_gives_the_same_trace_every_time) ... ok
test_the_wait_always_comes_before_the_click (NoScreensaverTest.ContractTests.test_the_wait_always_comes_before_the_click) ... ok
test_ordinary_input_three_steps_then_ctrl_c (NoScreensaverTest.FixtureTests.test_ordinary_input_three_steps_then_ctrl_c) ... ok
test_smallest_input_ctrl_c_during_the_first_wait (NoScreensaverTest.FixtureTests.test_smallest_input_ctrl_c_during_the_first_wait) ... ok
test_each_precondition_is_set_up_by_a_source_line (NoScreensaverTest.PreconditionTests.test_each_precondition_is_set_up_by_a_source_line) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.006s

OK
```
