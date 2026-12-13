#!/usr/bin/env python3
"""R35-T004 check: run the Profanity Checker invariant tests and save evidence.

Usage, from the repository root:
    python3 work/R35-T004/check.py              -> writes work/R35-T004/results.md
    python3 work/R35-T004/check.py --baseline   -> writes work/R35-T004/baseline.md
                                                   (run this before editing ProfanityChecker.py)

It runs only Profanity Checker/ProfanityInvariantTest.py with unittest (the test framework
the repository's existing tests use). That file runs only ProfanityChecker.py, with the
microphone, Google speech, NLTK, tkinter, purgomalum.com and VADER all replaced by fakes,
so nothing touches the network or the screen and no third-party package is needed.

Exit code: 0 only if at least one test ran and every test passed; otherwise 1.
"""
import datetime
import io
import os
import platform
import sys
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TEST_DIR = os.path.join(REPO, "Profanity Checker")
TEST_FILE = "ProfanityInvariantTest.py"
TEST_MODULE = "ProfanityInvariantTest"


def cell(value):
    """One markdown table cell: repr() keeps newlines, tabs and spaces visible."""
    text = value if isinstance(value, str) and "\n" not in value and "\t" not in value \
        else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def source_lines(module):
    for description, (filename, lines, code) in module.SOURCE_LINES.items():
        where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
        yield description, where, code


def write_evidence(path, run_label, command, result, log, module):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 else "FAIL"
    out = []
    out.append("# R35-T004 evidence: Profanity Checker invariant (property) tests\n")
    out.append("- Run: %s" % run_label)
    out.append("- Command: `%s`" % command)
    out.append("- Date (UTC): %s" % datetime.datetime.now(datetime.timezone.utc)
               .strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Tests run: %d, passed: %d, failures: %d, errors: %d -> **%s**\n"
               % (result.testsRun, passed, len(result.failures), len(result.errors), status))

    out.append("## Tool versions\n")
    out.append("| tool | version |\n|---|---|")
    out.append("| python | %s |" % platform.python_version())
    out.append("| platform | %s |" % platform.platform())
    out.append("| third-party packages | none needed (speech_recognition, requests, nltk, "
               "vaderSentiment and tkinter are replaced by fakes) |")

    if module is None:
        out.append("\nThe test module could not be loaded; see the unittest output below.")
    else:
        out.append("\n## The invariant\n")
        block = module.__doc__.split("The invariant under test")[1] \
            .split("The property is checked")[0].split("\n", 1)[1]
        out.append("```\n%s\n```" % textwrap.dedent(block).strip("\n"))

        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line(s) | code |\n|---|---|---|")
        for description, where, code in source_lines(module):
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures)\n")
        out.append("- **smallest**: %s" % cell(module.SMALLEST))
        out.append("- **ordinary**: %s" % cell(module.ORDINARY))
        out.append("- Both use VADER's real scores for their text.\n")
        out.append("Controlled outside world (fakes):\n")
        out.append("- NLTK stop words (a subset of NLTK's English list): %s"
                   % cell(module.STOP_WORDS))
        out.append("- WordNet lemmas for the plurals used: %s" % cell(module.LEMMAS))
        out.append("- tokenizer: `str.split` (the same tokens as NLTK's word_tokenize on "
                   "these inputs)")
        out.append("- fake purgomalum.com stars out: %s" % cell(module.FAKE_PROFANITY))
        out.append("- file dialog returns %s; microphone, Google speech, tkinter and "
                   "nltk.download are recorded, never real" % cell(module.AUDIO_FILE))
        out.append("- every run happens in a fresh temporary folder (the CSV is written there)")

        out.append("\n## Generator\n")
        out.append("- Seed: `%d`; cases: %d (case 1 is the readable small case %s)"
                   % (module.SEED, len(module.CASES), cell(module.READABLE_CASE)))
        out.append("- Cases 2-%d use each edge score once: %s; the rest use a random score "
                   "rounded to 4 decimals" % (len(module.EDGE_SCORES) + 1,
                                              cell(module.EDGE_SCORES)))
        out.append("- Mode: %s; transcript: 1-8 words from %s; earlier CSV runs: 0-2"
                   % (cell(module.MODES), cell(module.VOCABULARY)))
        out.append("- Each case runs 3 times, each in a fresh folder: as given, again, and "
                   "mirrored (score negated, pos and neg swapped)")

        out.append("\n## The %d generated cases\n" % len(module.CASE_TABLE))
        out.append("| case | mode | transcript | compound | earlier runs | filtered text | "
                   "expected label | actual label | expected mirror | actual mirror | result |")
        out.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for row in module.CASE_TABLE:
            out.append("| %d | %s | %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (
                row["case"], row["mode"], cell(row["text"]), row["compound"],
                row["prior_runs"], cell(row["filtered text"]), row["expected label"],
                row["actual label"], row["expected mirror"], row["actual mirror"],
                row["result"]))

        smallest = module.SMALLEST_FAILING.get("ProfanityChecker.py", "not run")
        out.append("\n**Smallest failing example on ProfanityChecker.py:** %s\n"
                   % ("none: the invariant held on every case" if smallest is None
                      else cell(smallest)))

        out.append("## The invariant broken on purpose (in a temporary copy)\n")
        out.append("| break | code changed | to | failing cases | smallest failing example "
                   "| first broken part |\n|---|---|---|---|---|---|")
        for row in module.BREAK_TABLE:
            out.append("| %s | %s | %s | %d of %d | %s | %s |" % (
                row["break"], cell(row["from"]), cell(row["to"]), row["failing cases"],
                len(module.CASES), cell(row["smallest failing example"]),
                row["first broken part"]))

        out.append("\n## Expected vs actual\n")
        out.append("| check | input | expected | actual | result |\n|---|---|---|---|---|")
        for row in module.REPORT:
            out.append("| %s | %s | %s | %s | %s |" % (
                row["check"], cell(row["input"]), cell(row["expected"]),
                cell(row["actual"]), row["result"]))

    out.append("\n## unittest output\n")
    out.append("```\n%s```" % log)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    baseline = "--baseline" in sys.argv[1:]
    command = "python3 work/R35-T004/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before ProfanityChecker.py was edited" if baseline
                 else "final, after the invariant was documented in ProfanityChecker.py")

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")

    module = sys.modules.get(TEST_MODULE)
    if module is not None:
        print("Preconditions (source lines):")
        for description, where, code in source_lines(module):
            print("  %-26s %s  <- %s" % (where, code, description))
        print("\nGenerated cases: %d (seed %d); failing: %d"
              % (len(module.CASE_TABLE), module.SEED,
                 sum(row["result"] == "FAIL" for row in module.CASE_TABLE)))
        print("Deliberate breaks:")
        for row in module.BREAK_TABLE:
            example = row["smallest failing example"]
            print("  %-36s caught in %3d cases; smallest: %s" % (
                row["break"], row["failing cases"],
                None if example is None else "%s, %r, score %s, %d earlier runs" % (
                    example["mode"], example["text"], example["scores"]["compound"],
                    example["prior_runs"])))

    write_evidence(out_file, run_label, command, result, log.getvalue(), module)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
