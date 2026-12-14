#!/usr/bin/env python3
"""R35-T010 check: mutation-resistant tests for get_file_access_time, with evidence.

Usage, from the repository root:
    python3 work/R35-T010/check.py              -> writes work/R35-T010/results.md
    python3 work/R35-T010/check.py --baseline   -> writes work/R35-T010/baseline.md
                                                   (run this before editing the source)

What it does:
  1. Runs Recently Accessed Files/RecentlyAccessedFilesTest.py with unittest (the test
     framework the repository's existing tests use) on the real source. All must pass.
  2. Makes throw-away copies of the source in a temporary folder, each with ONE
     plausible one-line mistake (a mutant), and runs the same tests on each copy. Every
     mutant must make the tests fail. The main mutant, getatime -> getmtime in
     get_file_access_time, must fail the named assertion
     "smallest file: returns its access time, as a float".
  3. Shows that a weak test (a new file whose times are not set; check that the result
     is a float within 5 seconds of now) passes for the main mutant as well as for the
     original, which is why the tests set the two times to different values.
  4. Checks the real source contains none of the mutants.
The tests only read/write files in temporary folders, with times set by os.utime.

Dependencies: none beyond Python 3 (the script uses only os and datetime).

A mutant only counts as killed if a BEHAVIOUR check fails. The precondition checks
also fail for every mutant (its source line changed), but that alone proves nothing.

Exit code: 0 only if all of 1-4 hold and at least one test ran; otherwise 1.
"""
import datetime
import importlib.util
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TEST_DIR = os.path.join(REPO, "Recently Accessed Files")
SOURCE = os.path.join(TEST_DIR, "recently_accessed_files.py")
TEST_FILE = "RecentlyAccessedFilesTest.py"
TEST_MODULE = "RecentlyAccessedFilesTest"

# (id, what the mistake is, exact text in the source, the mistaken text)
MAIN_MUTANT = ("M1", "get_file_access_time returns the MODIFICATION time (getatime -> getmtime)",
               "  return os.path.getatime(file_path)\n",
               "  return os.path.getmtime(file_path)\n")
OTHER_MUTANTS = [
    ("M2", "get_file_access_time returns the change/creation time (getatime -> getctime)",
     "  return os.path.getatime(file_path)\n", "  return os.path.getctime(file_path)\n"),
    ("M3", "get_file_access_time drops the fraction of a second (int(...))",
     "  return os.path.getatime(file_path)\n", "  return int(os.path.getatime(file_path))\n"),
    ("M4", "threshold boundary: >= becomes >",
     "file_access_time >= time_threshold", "file_access_time > time_threshold"),
    ("M5", "order: newest first becomes oldest first (reverse=True -> False)",
     "reverse=True)", "reverse=False)"),
    ("M6", "the sort uses the modification time instead of get_file_access_time",
     "key=lambda file_path: get_file_access_time(file_path)",
     "key=lambda file_path: os.path.getmtime(file_path)"),
]
MUTANTS = [MAIN_MUTANT] + OTHER_MUTANTS


def cell(value):
    text = value if isinstance(value, str) and "\n" not in value else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def read_source():
    with open(SOURCE) as f:
        return f.read()


def line_of(source, text):
    index = source.find(text.lstrip())
    return source.count("\n", 0, index) + 1 if index >= 0 else None


def run_mutant(mutant, source):
    """Copy the source with one mistake into a temp folder; run the tests there."""
    mid, what, old, new = mutant
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "recently_accessed_files.py"), "w") as f:
            f.write(source.replace(old, new))
        shutil.copy(os.path.join(TEST_DIR, TEST_FILE), folder)
        report_path = os.path.join(folder, "report.json")
        env = dict(os.environ, R35_T010_REPORT_JSON=report_path)
        proc = subprocess.run([sys.executable, "-B", "-m", "unittest", TEST_MODULE],
                              cwd=folder, env=env, capture_output=True, text=True, timeout=120)
        report = []
        if os.path.exists(report_path):
            with open(report_path) as f:
                report = json.load(f)
    failed = [row for row in report if row["result"] == "FAIL"]
    behaviour = [row for row in failed if not row["check"].startswith("precondition:")]
    summary = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else ""
    return {"id": mid, "what": what, "line": line_of(source, old), "old": old.strip(),
            "new": new.strip(), "exit": proc.returncode, "summary": summary,
            "failed": failed, "behaviour failed": behaviour,
            "killed": proc.returncode != 0 and bool(behaviour)}


def weak_test(mutant, source):
    """A weak test: create a file, do not set its times, and check that
    get_file_access_time returns a float within 5 seconds of now.
    Returns [(value, passes the weak test)] for the original and for the mutant."""
    results = []
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "new.txt")
        with open(path, "w") as f:
            f.write("hello\n")
        for name, text in (("original", source), ("mutant", source.replace(mutant[2],
                                                                          mutant[3]))):
            module_path = os.path.join(folder, name + "_raf.py")
            with open(module_path, "w") as f:
                f.write(text)
            spec = importlib.util.spec_from_file_location(name + "_raf", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            value = module.get_file_access_time(path)
            results.append((value, isinstance(value, float) and abs(value - time.time()) < 5))
    return results


def write_evidence(path, run_label, command, result, log, module, mutants, weak, clean):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    main = mutants[0]
    named = module.NAMED_ASSERTION if module else None
    main_named = [r for r in main["failed"] if r["check"] == named]
    ok = verdict(result, mutants, clean, named)
    out = []
    out.append("# R35-T010 evidence: mutation-resistant tests for get_file_access_time\n")
    out.append("- Run: %s" % run_label)
    out.append("- Command: `%s`" % command)
    out.append("- Date (UTC): %s" % datetime.datetime.now(datetime.timezone.utc)
               .strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Tests on the real source: %d run, %d passed, %d failures, %d errors"
               % (result.testsRun, passed, len(result.failures), len(result.errors)))
    out.append("- Mutants killed: %d of %d; main mutant failed the named assertion: %s"
               % (sum(m["killed"] for m in mutants), len(mutants),
                  "yes" if main_named else "NO"))
    out.append("- Real source contains no mutant: %s -> **%s**\n"
               % ("yes" if clean else "NO", "PASS" if ok else "FAIL"))

    out.append("## Tool versions\n")
    out.append("| tool | version |\n|---|---|")
    out.append("| python | %s |" % platform.python_version())
    out.append("| platform | %s |" % platform.platform())
    out.append("| third-party packages | none needed |")

    if module is not None:
        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line | code |\n|---|---|---|")
        for description, (filename, lines, code) in module.SOURCE_LINES.items():
            where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures), written by hand before the source was edited\n")
        for label, spec in (("smallest", module.FILE_SMALLEST), ("ordinary", module.FILE_ORDINARY)):
            out.append("- **%s file** `%s` (%d bytes): access time %s ns, modification time "
                       "%s ns -> expected `%r` (float)" % (
                           label, spec["name"], len(spec["content"]), spec["atime_ns"],
                           spec["mtime_ns"], spec["expected"]))
        out.append("- **smallest folder**: empty -> expected `[]`")
        out.append("- **ordinary folder** (access s, modification s): %s -> expected %s; "
                   "with time_threshold %d -> %s" % (
                       ", ".join("`%s` %s" % (n, t) for n, t in
                                 module.FOLDER_ORDINARY["files"].items()),
                       cell(module.FOLDER_ORDINARY["expected"]),
                       module.FOLDER_ORDINARY["threshold"],
                       cell(module.FOLDER_ORDINARY["expected with threshold"])))

    out.append("\n## The main mutant\n")
    out.append("%s, in a throw-away copy only: L%s %s -> %s\n" % (
        main["what"], main["line"], cell(main["old"]), cell(main["new"])))
    if main_named:
        row = main_named[0]
        out.append("It fails the named assertion **%s**: expected %s, actual %s. The reason "
                   "is semantic: the mutant returns the file's modification time "
                   "(900,000,000 s), not its access time (1,000,000,000 s).\n"
                   % (row["check"], cell(row["expected"]), cell(row["actual"])))
    out.append("A weak test (a new file whose times are not set; is the result a float "
               "within 5 seconds of now?) does not catch it: original `%r` -> %s, mutant "
               "`%r` -> %s. A new file's access and modification times are (almost) the "
               "same, so only a file whose two times differ can tell them apart." % (
                   weak[0][0], "passes" if weak[0][1] else "fails",
                   weak[1][0], "passes" if weak[1][1] else "fails"))

    out.append("\n## All mutants (each one alone, in a throw-away copy)\n")
    out.append("Killed = at least one behaviour check failed. Every mutant also fails its "
               "precondition check (the source line changed); those are not counted.\n")
    out.append("| mutant | mistake | line | changed to | result | behaviour checks that failed |")
    out.append("|---|---|---|---|---|---|")
    for m in mutants:
        out.append("| %s | %s | L%s | %s | %s | %s |" % (
            m["id"], m["what"], m["line"], cell(m["new"]),
            "KILLED (%s)" % m["summary"] if m["killed"] else "**SURVIVED**",
            "<br>".join(r["check"] for r in m["behaviour failed"]) or "none"))

    if module is not None:
        out.append("\n## Expected vs actual (real source)\n")
        out.append("| check | input | expected | actual | result |\n|---|---|---|---|---|")
        for row in module.REPORT:
            out.append("| %s | %s | %s | %s | %s |" % (
                row["check"], cell(row["input"]), cell(row["expected"]),
                cell(row["actual"]), row["result"]))

    out.append("\n## unittest output (real source)\n")
    out.append("```\n%s```" % log)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def verdict(result, mutants, clean, named):
    main_named = any(r["check"] == named for r in mutants[0]["failed"])
    return (result.wasSuccessful() and result.testsRun > 0 and clean and main_named
            and all(m["killed"] for m in mutants))


def main():
    baseline = "--baseline" in sys.argv[1:]
    command = "python3 work/R35-T010/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before recently_accessed_files.py was edited" if baseline
                 else "final, after the protected condition was documented")

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")
    module = sys.modules.get(TEST_MODULE)

    source = read_source()
    clean = all(source.count(old) == 1 and new.strip() not in source
                for _, _, old, new in MUTANTS)
    print("Real source has each target line once and no mutant: %s" % ("yes" if clean else "NO"))

    print("\nMutants (each in a throw-away copy):")
    mutants = []
    for mutant in MUTANTS:
        m = run_mutant(mutant, source)
        mutants.append(m)
        print("  %s L%s %-48s %s" % (m["id"], m["line"], m["new"][:48],
                                     "KILLED" if m["killed"] else "SURVIVED"))
        for row in m["behaviour failed"]:
            print("       failed: %s" % row["check"])
    weak = weak_test(MAIN_MUTANT, source)
    print("\nWeak test (new file, times not set, float within 5 s of now): original %s, "
          "mutant %s" % ("passes" if weak[0][1] else "fails",
                          "passes -> the weak test misses M1" if weak[1][1] else "fails"))

    named = module.NAMED_ASSERTION if module else None
    write_evidence(out_file, run_label, command, result, log.getvalue(), module, mutants,
                   weak, clean)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))
    ok = verdict(result, mutants, clean, named)
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
