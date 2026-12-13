"""Failure-path tests for getInformation in University Rankings/univRanking.py
(task R35-T008: failure-path coverage).

Run them with:  python3 work/R35-T008/check.py   (from the repository root)

getInformation(selectedCountry, rankingFileName, capitalsFileName) returns nothing. It
reads the two CSV files with pandas and writes its report to output.txt in the current
folder.

The failure branch covered here:
  If no row of the ranking file has Country exactly equal to selectedCountry (a typo,
  different capital letters, or a country with no ranked university), the counting loop
  leaves number_of_universities at 0, and the average-score line
      averageScore = university_score / number_of_universities      (L85 originally)
  raises ZeroDivisionError. By then output.txt has been emptied and parts 1-3 of the
  report (built from countries_lst and continents_lst) are written; parts 4-5 have
  nothing to list for such a country.

What the caller must be able to rely on after that failure (checked below):
  - the exception is ZeroDivisionError, raised on that line, by getInformation;
  - the two input files are unchanged and no other file is created;
  - output.txt holds parts 1-3, and holds them at once: it must not depend on whether
    the caller still keeps the exception object;
  - a later valid call writes its full, correct report, and that report stays correct
    even if the caller kept the earlier exception and lets go of it afterwards.
The last two are not true of the original code: output.txt is opened at L23 and never
closed, so the failed call's lines wait in memory until its frame is freed, and are then
written over the start of whatever output.txt holds by then. These tests were written
first and fail on the original code (see work/R35-T008/baseline.md).

What the tests control:
  - files:    every run happens in a fresh temporary folder holding only the two CSV
              fixtures below; output.txt is written there, never in the repository.
  - keyboard: the file calls __main__() when loaded (it asks for a country with
              input()). The tests load it with input() replaced by a function that
              stops the load at that prompt, so only getInformation is used.
  - network, clock: not used by the code.
Needs pandas (python3 -m pip install pandas); check.py reports it if it is missing.

All literal inputs and expected outputs below were written by hand from reading the
source, before the source was edited.
"""
import gc
import os
import tempfile
import unittest
import warnings
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "univRanking.py")

# Filled while the tests run; work/R35-T008/check.py writes them into the evidence file.
REPORT = []        # every check: {check, input, expected, actual, result}
SOURCE_LINES = {}  # precondition -> (file, [all line numbers], line that matters, code)
FAILURES = {}      # failure case -> what was observed at the moment of failure
WARNINGS = {}      # call -> warnings Python reported during it


class StopAtPrompt(Exception):
    """Raised instead of waiting for the keyboard when the file asks for a country."""


def load_get_information():
    """Run univRanking.py unchanged, but stop it at its input() prompt (L186), after
    getInformation is defined and before anything is read or written."""
    prompts = []

    def fake_input(prompt=""):
        prompts.append(prompt)
        raise StopAtPrompt

    namespace = {"__name__": "univRanking", "__file__": SCRIPT}
    with open(SCRIPT) as f:
        code = compile(f.read(), SCRIPT, "exec")
    with mock.patch("builtins.input", fake_input):
        try:
            exec(code, namespace)
        except StopAtPrompt:
            pass
    return namespace["getInformation"], prompts


getInformation, LOAD_PROMPTS = load_get_information()

# ---------------------------------------------------------------------------
# Inputs and expected results (literal, worked out by hand from the source)
# ---------------------------------------------------------------------------
# Smallest valid input: one university and one capital.
SMALLEST = {
    "ranking": "Institution name,Country,Score\n"
               "University of Tokyo,Japan,90.0\n",
    "capitals": "Country Name,Continent,Capital\n"
                "Japan,Asia,Tokyo\n",
}
SMALLEST_REPORT = (
    "Total number of Universities => 1\n"
    "Available countries => Japan\n"
    "Available Continents => Asia\n"
    "At international rank => 1 the university name is => University of Tokyo\n"
    "At national rank => 1 the university name is => University of Tokyo\n"
    "The average score => 90.0%\n"
    "The relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\n"
    "The capital is => Tokyo\n"
    "The universities that contain the capital name => \n"
    "#1 University of Tokyo\n"
)

# Ordinary input: six universities in four countries.
ORDINARY = {
    "ranking": "Institution name,Country,Score\n"
               "Harvard University,USA,100.0\n"
               "University of Tokyo,Japan,90.0\n"
               "University of Oxford,United Kingdom,88.0\n"
               "Kyoto University,Japan,80.0\n"
               "Tokyo Institute of Technology,Japan,70.0\n"
               "Cairo University,Egypt,60.0\n",
    "capitals": "Country Name,Continent,Capital\n"
                "USA,North America,Washington\n"
                "Japan,Asia,Tokyo\n"
                "United Kingdom,Europe,London\n"
                "Egypt,Africa,Cairo\n",
}
# Japan: rows 2, 4, 5; average (90 + 80 + 70) / 3 = 80.0; best score in the Asia list
# (L117) = 90.0; relative 80.0 / 90.0 x 100 = 88.888... -> 88.9; capital Tokyo is in
# the names of rows 2 and 5.
ORDINARY_REPORT = (
    "Total number of Universities => 6\n"
    "Available countries => USA, Japan, United Kingdom, Egypt\n"
    "Available Continents => North America, Asia, Europe, Africa\n"
    "At international rank => 2 the university name is => University of Tokyo\n"
    "At international rank => 4 the university name is => Kyoto University\n"
    "At international rank => 5 the university name is => Tokyo Institute of Technology\n"
    "At national rank => 1 the university name is => University of Tokyo\n"
    "At national rank => 2 the university name is => Kyoto University\n"
    "At national rank => 3 the university name is => Tokyo Institute of Technology\n"
    "The average score => 80.0%\n"
    "The relative score to the top university in Asia is => (80.0 / 90.0) x 100% = 88.9%\n"
    "The capital is => Tokyo\n"
    "The universities that contain the capital name => \n"
    "#1 University of Tokyo\n"
    "#2 Tokyo Institute of Technology\n"
)

# Failure cases: a country with no row in the ranking file.
FAILURE_CASES = {
    "smallest": {
        "files": SMALLEST, "country": "France",   # not in the file at all
        "partial report": "Total number of Universities => 1\n"
                          "Available countries => Japan\n"
                          "Available Continents => Asia\n",
        "state": {"counter": 1, "number_of_universities": 0, "university_score": 0,
                  "countries_lst": ["Japan"], "continents_lst": ["Asia"]},
        "then": ("Japan", SMALLEST_REPORT),
    },
    "ordinary": {
        "files": ORDINARY, "country": "japan",    # typo: lower-case j
        "partial report": "Total number of Universities => 6\n"
                          "Available countries => USA, Japan, United Kingdom, Egypt\n"
                          "Available Continents => North America, Asia, Europe, Africa\n",
        "state": {"counter": 6, "number_of_universities": 0, "university_score": 0,
                  "countries_lst": ["USA", "Japan", "United Kingdom", "Egypt"],
                  "continents_lst": ["North America", "Asia", "Europe", "Africa"]},
        "then": ("Japan", ORDINARY_REPORT),
    },
    "empty files": {
        "files": {"ranking": "Institution name,Country,Score\n",
                  "capitals": "Country Name,Continent,Capital\n"},
        "country": "Japan",
        "partial report": "Total number of Universities => 0\n"
                          "Available countries => \n"
                          "Available Continents => \n",
        "state": {"counter": 0, "number_of_universities": 0, "university_score": 0,
                  "countries_lst": [], "continents_lst": []},
        "then": None,
    },
}

THE_DIVISION = "averageScore = university_score / number_of_universities"

# Each precondition with the code that sets it up: (description, accepted code lines,
# how many times that line appears in the file, which appearance matters: 1 = first).
# Where the repair changes a line, both the original and the repaired form are listed.
PRECONDITIONS = [
    ("countries_lst starts empty and is filled from the capitals file (part 2)",
     ["countries_lst = []"], 1, 1),
    ("continents_lst starts empty and is filled from the capitals file (part 3)",
     ["continents_lst = []"], 1, 1),
    ("the ranking file is read with pandas", ["TopUni = pd.read_csv(rankingFileName)"], 4, 1),
    ("output.txt is emptied before the country is looked at (and never closed)",
     ['file = open("output.txt", "w")', 'file = open("output.txt", "w", buffering=1)'], 1, 1),
    ("the count of the country's universities starts at 0",
     ["number_of_universities = 0"], 2, 1),
    ("only an exact, case-sensitive match is counted",
     ["if selectedCountry == country:"], 3, 1),
    ("THE FAILURE LINE: dividing by a count of 0 raises ZeroDivisionError",
     [THE_DIVISION], 2, 1),
    ("loading the file asks for a country (so the tests stop it there)", ["__main__()"], 1, 1),
]


def write_inputs(folder, files):
    for name, key in (("TopUni.csv", "ranking"), ("capitals.csv", "capitals")):
        with open(os.path.join(folder, name), "w", newline="") as f:
            f.write(files[key])


def read(folder, name):
    with open(os.path.join(folder, name), newline="") as f:
        return f.read()


def call(folder, country, label):
    """Call getInformation in `folder`. Returns (return value, None) on success, or
    (None, observed) when it raises, where `observed` describes the failure: the
    exception, the line it was raised on, the function's variables at that moment, and
    output.txt while the caller still holds the exception and after releasing it."""
    old_cwd = os.getcwd()
    os.chdir(folder)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                return_value = getInformation(country, "TopUni.csv", "capitals.csv")
                observed = None
            except Exception as error:  # noqa: the failure path under test
                tb = error.__traceback__
                while tb.tb_next is not None:
                    tb = tb.tb_next
                variables = tb.tb_frame.f_locals
                observed = {
                    "exception": "%s: %s" % (type(error).__name__, error),
                    "function": tb.tb_frame.f_code.co_name,
                    "line": tb.tb_lineno,
                    "state": {name: (list(variables[name]) if isinstance(variables[name], list)
                                     else variables[name])
                              for name in FAILURE_CASES["ordinary"]["state"]},
                    "output.txt while the exception is held": read(folder, "output.txt"),
                }
                return_value = None
                del tb, variables, error
            gc.collect()  # the failed call's frame (and its open output.txt) is now gone
            if observed is not None:
                observed["output.txt after the exception is released"] = read(folder,
                                                                              "output.txt")
        WARNINGS[label] = sorted({"%s: %s" % (w.category.__name__, str(w.message).split(" mode=")[0])
                                  for w in caught})
    finally:
        os.chdir(old_cwd)
    return return_value, observed


def division_line():
    with open(SCRIPT) as f:
        lines = [line.split("  #")[0].strip() for line in f.read().splitlines()]
    return lines.index(THE_DIVISION) + 1


class FailurePathTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({"check": name, "input": given, "expected": expected, "actual": actual,
                       "result": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))


class PreconditionTests(FailurePathTest):
    """Each precondition is named together with the source line that sets it up."""

    def test_each_precondition_is_set_up_by_a_source_line(self):
        with open(SCRIPT) as f:
            lines = [line.split("  #")[0].strip() for line in f.read().splitlines()]
        for description, accepted, count, which in PRECONDITIONS:
            found = [n for n, line in enumerate(lines, start=1) if line in accepted]
            code = lines[found[0] - 1] if found else " or ".join(accepted)
            SOURCE_LINES[description] = ("univRanking.py", found,
                                         found[which - 1] if len(found) >= which else None,
                                         code)
            self.check("precondition: " + description, accepted, count, len(found))

    def test_loading_the_file_stops_at_its_prompt(self):
        self.check("loading univRanking.py asks once for a country", "univRanking.py",
                   ["input the country you want to look at: "], LOAD_PROMPTS)


class FailureTests(FailurePathTest):
    """A country with no university in the ranking file reaches the division and fails."""

    def run_failure(self, name):
        case = FAILURE_CASES[name]
        given = "%s input, country %r" % (name, case["country"])
        with tempfile.TemporaryDirectory() as folder:
            write_inputs(folder, case["files"])
            with open(os.path.join(folder, "output.txt"), "w") as f:
                f.write("report from an earlier run\n")
            return_value, observed = call(folder, case["country"], "fails: " + given)
            FAILURES[name] = dict(observed or {}, country=case["country"])
            self.assertIsNotNone(observed, "%s: getInformation did not raise" % given)
            held = observed["output.txt while the exception is held"]
            self.check(name + ": exception", given, "ZeroDivisionError: division by zero",
                       observed["exception"])
            self.check(name + ": raised in getInformation on the division line", given,
                       ("getInformation", division_line()),
                       (observed["function"], observed["line"]))
            self.check(name + ": state at the failure", given, case["state"], observed["state"])
            self.check(name + ": output.txt afterwards (earlier report replaced by parts 1-3)",
                       given, case["partial report"],
                       observed["output.txt after the exception is released"])
            self.check(name + ": input files unchanged, no other file created", given,
                       (case["files"]["ranking"], case["files"]["capitals"],
                        ["TopUni.csv", "capitals.csv", "output.txt"]),
                       (read(folder, "TopUni.csv"), read(folder, "capitals.csv"),
                        sorted(os.listdir(folder))))
            if case["then"]:
                country, expected_report = case["then"]
                return_value, observed = call(folder, country,
                                              "then succeeds: %s, %r" % (name, country))
                self.check(name + ": the next valid call (%r) succeeds" % country, given,
                           (None, None), (observed, return_value))
                self.check(name + ": ... and writes the full report", given,
                           expected_report, read(folder, "output.txt"))
            # Checked last, so the baseline also records every check above.
            self.check(name + ": output.txt while the caller still holds the exception",
                       given, case["partial report"], held)

    def test_smallest_input_country_not_in_the_file(self):
        self.run_failure("smallest")

    def test_ordinary_input_country_typed_in_lower_case(self):
        self.run_failure("ordinary")

    def test_empty_files_reach_the_same_line(self):
        self.run_failure("empty files")

    def test_a_kept_exception_does_not_change_a_later_valid_report(self):
        # A caller that keeps the error (to show it later, or Python's own interactive
        # prompt, which keeps the last error), then runs a valid report on another file,
        # then lets go of the error. The valid report must stay as it was.
        given = "ordinary input, country 'japan'; then smallest input, country 'Japan'"
        kept = []
        old_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", ResourceWarning)
                    write_inputs(folder, ORDINARY)
                    try:
                        getInformation("japan", "TopUni.csv", "capitals.csv")
                    except ZeroDivisionError as error:
                        kept.append(error)
                    write_inputs(folder, SMALLEST)
                    getInformation("Japan", "TopUni.csv", "capitals.csv")
                    before = read(folder, "output.txt")
                    kept.clear()
                    gc.collect()
                    after = read(folder, "output.txt")
            finally:
                os.chdir(old_cwd)
        FAILURES["kept exception"] = {"country": "japan, then Japan on other files",
                                      "report before letting go": before,
                                      "report after letting go": after}
        self.check("kept exception: valid report right after the valid call", given,
                   SMALLEST_REPORT, before)
        self.check("kept exception: the same report after the caller lets go of the "
                   "earlier exception", given, SMALLEST_REPORT, after)


class SuccessTests(FailurePathTest):
    """The same fixtures with a country that is in the file: the reports, by hand."""

    def run_success(self, name, files, country, expected_report):
        with tempfile.TemporaryDirectory() as folder:
            write_inputs(folder, files)
            return_value, observed = call(folder, country, "succeeds: %s, %r" % (name, country))
            self.check("%s, %r: no exception, returns None" % (name, country), name,
                       (None, None), (observed, return_value))
            self.check("%s, %r: output.txt" % (name, country), name, expected_report,
                       read(folder, "output.txt"))

    def test_smallest_input(self):
        self.run_success("smallest", SMALLEST, "Japan", SMALLEST_REPORT)

    def test_ordinary_input(self):
        self.run_success("ordinary", ORDINARY, "Japan", ORDINARY_REPORT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
