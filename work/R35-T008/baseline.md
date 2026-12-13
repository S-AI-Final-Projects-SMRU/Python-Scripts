# R35-T008 evidence: getInformation failure path

- Run: baseline, before univRanking.py was edited
- Command: `python3 work/R35-T008/check.py --baseline`
- Date (UTC): 2026-12-13 11:54:49
- Tests run: 8, passed: 4, failures: 4, errors: 0 -> **FAIL**

## Tool versions

| tool | version |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39 |
| pandas | 3.0.5 |
| numpy (used by pandas) | 2.5.3 |

## Preconditions and the source lines that set each one up

| precondition | source line | code |
|---|---|---|
| countries_lst starts empty and is filled from the capitals file (part 2) | univRanking.py:L16 | `countries_lst = []` |
| continents_lst starts empty and is filled from the capitals file (part 3) | univRanking.py:L17 | `continents_lst = []` |
| the ranking file is read with pandas | univRanking.py:L18 (of L18, L75, L90, L165) | `TopUni = pd.read_csv(rankingFileName)` |
| output.txt is emptied before the country is looked at (and never closed) | univRanking.py:L23 | `file = open("output.txt", "w")` |
| the count of the country's universities starts at 0 | univRanking.py:L73 (of L73, L88) | `number_of_universities = 0` |
| only an exact, case-sensitive match is counted | univRanking.py:L79 (of L79, L104, L112) | `if selectedCountry == country:` |
| THE FAILURE LINE: dividing by a count of 0 raises ZeroDivisionError | univRanking.py:L85 (of L85, L109) | `averageScore = university_score / number_of_universities` |
| loading the file asks for a country (so the tests stop it there) | univRanking.py:L192 | `__main__()` |

## Inputs (fixtures)

- **smallest**: `TopUni.csv` `'Institution name,Country,Score\nUniversity of Tokyo,Japan,90.0\n'`, `capitals.csv` `'Country Name,Continent,Capital\nJapan,Asia,Tokyo\n'`
- **ordinary**: `TopUni.csv` `'Institution name,Country,Score\nHarvard University,USA,100.0\nUniversity of Tokyo,Japan,90.0\nUniversity of Oxford,United Kingdom,88.0\nKyoto University,Japan,80.0\nTokyo Institute of Technology,Japan,70.0\nCairo University,Egypt,60.0\n'`, `capitals.csv` `'Country Name,Continent,Capital\nUSA,North America,Washington\nJapan,Asia,Tokyo\nUnited Kingdom,Europe,London\nEgypt,Africa,Cairo\n'`
- **empty files**: only the header row in each file
- failing countries: smallest `'France'` (not in the file), ordinary `'japan'` (lower-case typo), empty files `'Japan'`; then `'Japan'` succeeds
- before each failing call, output.txt holds `'report from an earlier run\n'`

## The failure, as observed

| case | country | exception | raised in, line | state at that moment |
|---|---|---|---|---|
| smallest | `France` | `ZeroDivisionError: division by zero` | `getInformation, L85` | `{'counter': 1, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': ['Japan'], 'continents_lst': ['Asia']}` |
| ordinary | `japan` | `ZeroDivisionError: division by zero` | `getInformation, L85` | `{'counter': 6, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': ['USA', 'Japan', 'United Kingdom', 'Egypt'], 'continents_lst': ['North America', 'Asia', 'Europe', 'Africa']}` |
| empty files | `Japan` | `ZeroDivisionError: division by zero` | `getInformation, L85` | `{'counter': 0, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': [], 'continents_lst': []}` |

**smallest**: output.txt while the caller still holds the exception:

_(empty file)_

output.txt after the exception is released:

```
Total number of Universities => 1
Available countries => Japan
Available Continents => Asia
```

**ordinary**: output.txt while the caller still holds the exception:

_(empty file)_

output.txt after the exception is released:

```
Total number of Universities => 6
Available countries => USA, Japan, United Kingdom, Egypt
Available Continents => North America, Asia, Europe, Africa
```

**empty files**: output.txt while the caller still holds the exception:

_(empty file)_

output.txt after the exception is released:

```
Total number of Universities => 0
Available countries => 
Available Continents => 
```

**kept exception** (failed call on the ordinary files is kept; valid call on the smallest files; then the error is let go). output.txt right after the valid call:

```
Total number of Universities => 1
Available countries => Japan
Available Continents => Asia
At international rank => 1 the university name is => University of Tokyo
At national rank => 1 the university name is => University of Tokyo
The average score => 90.0%
The relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%
The capital is => Tokyo
The universities that contain the capital name => 
#1 University of Tokyo
```

output.txt after the caller lets go of the kept error:

```
Total number of Universities => 6
Available countries => USA, Japan, United Kingdom, Egypt
Available Continents => North America, Asia, Europe, Africa
sity of Tokyo
At national rank => 1 the university name is => University of Tokyo
The average score => 90.0%
The relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%
The capital is => Tokyo
The universities that contain the capital name => 
#1 University of Tokyo
```

## Expected reports for the valid calls (written by hand)

smallest, `'Japan'`:

```
Total number of Universities => 1
Available countries => Japan
Available Continents => Asia
At international rank => 1 the university name is => University of Tokyo
At national rank => 1 the university name is => University of Tokyo
The average score => 90.0%
The relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%
The capital is => Tokyo
The universities that contain the capital name => 
#1 University of Tokyo
```

ordinary, `'Japan'`:

```
Total number of Universities => 6
Available countries => USA, Japan, United Kingdom, Egypt
Available Continents => North America, Asia, Europe, Africa
At international rank => 2 the university name is => University of Tokyo
At international rank => 4 the university name is => Kyoto University
At international rank => 5 the university name is => Tokyo Institute of Technology
At national rank => 1 the university name is => University of Tokyo
At national rank => 2 the university name is => Kyoto University
At national rank => 3 the university name is => Tokyo Institute of Technology
The average score => 80.0%
The relative score to the top university in Asia is => (80.0 / 90.0) x 100% = 88.9%
The capital is => Tokyo
The universities that contain the capital name => 
#1 University of Tokyo
#2 Tokyo Institute of Technology
```

## Warnings Python reported during each call

| call | warnings |
|---|---|
| fails: empty files input, country 'Japan' | `ResourceWarning: unclosed file <_io.TextIOWrapper name='output.txt'` |
| fails: ordinary input, country 'japan' | `ResourceWarning: unclosed file <_io.TextIOWrapper name='output.txt'` |
| then succeeds: ordinary, 'Japan' | `ResourceWarning: unclosed file <_io.TextIOWrapper name='output.txt'` |
| fails: smallest input, country 'France' | `ResourceWarning: unclosed file <_io.TextIOWrapper name='output.txt'` |
| then succeeds: smallest, 'Japan' | `ResourceWarning: unclosed file <_io.TextIOWrapper name='output.txt'` |
| succeeds: ordinary, 'Japan' | `ResourceWarning: unclosed file <_io.TextIOWrapper name='output.txt'` |
| succeeds: smallest, 'Japan' | `ResourceWarning: unclosed file <_io.TextIOWrapper name='output.txt'` |

## Expected vs actual

| check | input | expected | actual | result |
|---|---|---|---|---|
| kept exception: valid report right after the valid call | `ordinary input, country 'japan'; then smallest input, country 'Japan'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | PASS |
| kept exception: the same report after the caller lets go of the earlier exception | `ordinary input, country 'japan'; then smallest input, country 'Japan'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\nsity of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | FAIL |
| empty files: exception | `empty files input, country 'Japan'` | `ZeroDivisionError: division by zero` | `ZeroDivisionError: division by zero` | PASS |
| empty files: raised in getInformation on the division line | `empty files input, country 'Japan'` | `('getInformation', 85)` | `('getInformation', 85)` | PASS |
| empty files: state at the failure | `empty files input, country 'Japan'` | `{'counter': 0, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': [], 'continents_lst': []}` | `{'counter': 0, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': [], 'continents_lst': []}` | PASS |
| empty files: output.txt afterwards (earlier report replaced by parts 1-3) | `empty files input, country 'Japan'` | `'Total number of Universities => 0\nAvailable countries => \nAvailable Continents => \n'` | `'Total number of Universities => 0\nAvailable countries => \nAvailable Continents => \n'` | PASS |
| empty files: input files unchanged, no other file created | `empty files input, country 'Japan'` | `('Institution name,Country,Score\n', 'Country Name,Continent,Capital\n', ['TopUni.csv', 'capitals.csv', 'output.txt'])` | `('Institution name,Country,Score\n', 'Country Name,Continent,Capital\n', ['TopUni.csv', 'capitals.csv', 'output.txt'])` | PASS |
| empty files: output.txt while the caller still holds the exception | `empty files input, country 'Japan'` | `'Total number of Universities => 0\nAvailable countries => \nAvailable Continents => \n'` | `` | FAIL |
| ordinary: exception | `ordinary input, country 'japan'` | `ZeroDivisionError: division by zero` | `ZeroDivisionError: division by zero` | PASS |
| ordinary: raised in getInformation on the division line | `ordinary input, country 'japan'` | `('getInformation', 85)` | `('getInformation', 85)` | PASS |
| ordinary: state at the failure | `ordinary input, country 'japan'` | `{'counter': 6, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': ['USA', 'Japan', 'United Kingdom', 'Egypt'], 'continents_lst': ['North America', 'Asia', 'Europe', 'Africa']}` | `{'counter': 6, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': ['USA', 'Japan', 'United Kingdom', 'Egypt'], 'continents_lst': ['North America', 'Asia', 'Europe', 'Africa']}` | PASS |
| ordinary: output.txt afterwards (earlier report replaced by parts 1-3) | `ordinary input, country 'japan'` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\n'` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\n'` | PASS |
| ordinary: input files unchanged, no other file created | `ordinary input, country 'japan'` | `('Institution name,Country,Score\nHarvard University,USA,100.0\nUniversity of Tokyo,Japan,90.0\nUniversity of Oxford,United Kingdom,88.0\nKyoto University,Japan,80.0\nTokyo Institute of Technology,Japan,70.0\nCairo University,Egypt,60.0\n', 'Country Name,Continent,Capital\nUSA,North America,Washington\nJapan,Asia,Tokyo\nUnited Kingdom,Europe,London\nEgypt,Africa,Cairo\n', ['TopUni.csv', 'capitals.csv', 'output.txt'])` | `('Institution name,Country,Score\nHarvard University,USA,100.0\nUniversity of Tokyo,Japan,90.0\nUniversity of Oxford,United Kingdom,88.0\nKyoto University,Japan,80.0\nTokyo Institute of Technology,Japan,70.0\nCairo University,Egypt,60.0\n', 'Country Name,Continent,Capital\nUSA,North America,Washington\nJapan,Asia,Tokyo\nUnited Kingdom,Europe,London\nEgypt,Africa,Cairo\n', ['TopUni.csv', 'capitals.csv', 'output.txt'])` | PASS |
| ordinary: the next valid call ('Japan') succeeds | `ordinary input, country 'japan'` | `(None, None)` | `(None, None)` | PASS |
| ordinary: ... and writes the full report | `ordinary input, country 'japan'` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\nAt international rank => 2 the university name is => University of Tokyo\nAt international rank => 4 the university name is => Kyoto University\nAt international rank => 5 the university name is => Tokyo Institute of Technology\nAt national rank => 1 the university name is => University of Tokyo\nAt national rank => 2 the university name is => Kyoto University\nAt national rank => 3 the university name is => Tokyo Institute of Technology\nThe average score => 80.0%\nThe relative score to the top university in Asia is => (80.0 / 90.0) x 100% = 88.9%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n#2 Tokyo Institute of Technology\n'` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\nAt international rank => 2 the university name is => University of Tokyo\nAt international rank => 4 the university name is => Kyoto University\nAt international rank => 5 the university name is => Tokyo Institute of Technology\nAt national rank => 1 the university name is => University of Tokyo\nAt national rank => 2 the university name is => Kyoto University\nAt national rank => 3 the university name is => Tokyo Institute of Technology\nThe average score => 80.0%\nThe relative score to the top university in Asia is => (80.0 / 90.0) x 100% = 88.9%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n#2 Tokyo Institute of Technology\n'` | PASS |
| ordinary: output.txt while the caller still holds the exception | `ordinary input, country 'japan'` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\n'` | `` | FAIL |
| smallest: exception | `smallest input, country 'France'` | `ZeroDivisionError: division by zero` | `ZeroDivisionError: division by zero` | PASS |
| smallest: raised in getInformation on the division line | `smallest input, country 'France'` | `('getInformation', 85)` | `('getInformation', 85)` | PASS |
| smallest: state at the failure | `smallest input, country 'France'` | `{'counter': 1, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': ['Japan'], 'continents_lst': ['Asia']}` | `{'counter': 1, 'number_of_universities': 0, 'university_score': 0, 'countries_lst': ['Japan'], 'continents_lst': ['Asia']}` | PASS |
| smallest: output.txt afterwards (earlier report replaced by parts 1-3) | `smallest input, country 'France'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\n'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\n'` | PASS |
| smallest: input files unchanged, no other file created | `smallest input, country 'France'` | `('Institution name,Country,Score\nUniversity of Tokyo,Japan,90.0\n', 'Country Name,Continent,Capital\nJapan,Asia,Tokyo\n', ['TopUni.csv', 'capitals.csv', 'output.txt'])` | `('Institution name,Country,Score\nUniversity of Tokyo,Japan,90.0\n', 'Country Name,Continent,Capital\nJapan,Asia,Tokyo\n', ['TopUni.csv', 'capitals.csv', 'output.txt'])` | PASS |
| smallest: the next valid call ('Japan') succeeds | `smallest input, country 'France'` | `(None, None)` | `(None, None)` | PASS |
| smallest: ... and writes the full report | `smallest input, country 'France'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | PASS |
| smallest: output.txt while the caller still holds the exception | `smallest input, country 'France'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\n'` | `` | FAIL |
| precondition: countries_lst starts empty and is filled from the capitals file (part 2) | `['countries_lst = []']` | `1` | `1` | PASS |
| precondition: continents_lst starts empty and is filled from the capitals file (part 3) | `['continents_lst = []']` | `1` | `1` | PASS |
| precondition: the ranking file is read with pandas | `['TopUni = pd.read_csv(rankingFileName)']` | `4` | `4` | PASS |
| precondition: output.txt is emptied before the country is looked at (and never closed) | `['file = open("output.txt", "w")', 'file = open("output.txt", "w", buffering=1)']` | `1` | `1` | PASS |
| precondition: the count of the country's universities starts at 0 | `['number_of_universities = 0']` | `2` | `2` | PASS |
| precondition: only an exact, case-sensitive match is counted | `['if selectedCountry == country:']` | `3` | `3` | PASS |
| precondition: THE FAILURE LINE: dividing by a count of 0 raises ZeroDivisionError | `['averageScore = university_score / number_of_universities']` | `2` | `2` | PASS |
| precondition: loading the file asks for a country (so the tests stop it there) | `['__main__()']` | `1` | `1` | PASS |
| loading univRanking.py asks once for a country | `univRanking.py` | `['input the country you want to look at: ']` | `['input the country you want to look at: ']` | PASS |
| ordinary, 'Japan': no exception, returns None | `ordinary` | `(None, None)` | `(None, None)` | PASS |
| ordinary, 'Japan': output.txt | `ordinary` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\nAt international rank => 2 the university name is => University of Tokyo\nAt international rank => 4 the university name is => Kyoto University\nAt international rank => 5 the university name is => Tokyo Institute of Technology\nAt national rank => 1 the university name is => University of Tokyo\nAt national rank => 2 the university name is => Kyoto University\nAt national rank => 3 the university name is => Tokyo Institute of Technology\nThe average score => 80.0%\nThe relative score to the top university in Asia is => (80.0 / 90.0) x 100% = 88.9%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n#2 Tokyo Institute of Technology\n'` | `'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\nAt international rank => 2 the university name is => University of Tokyo\nAt international rank => 4 the university name is => Kyoto University\nAt international rank => 5 the university name is => Tokyo Institute of Technology\nAt national rank => 1 the university name is => University of Tokyo\nAt national rank => 2 the university name is => Kyoto University\nAt national rank => 3 the university name is => Tokyo Institute of Technology\nThe average score => 80.0%\nThe relative score to the top university in Asia is => (80.0 / 90.0) x 100% = 88.9%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n#2 Tokyo Institute of Technology\n'` | PASS |
| smallest, 'Japan': no exception, returns None | `smallest` | `(None, None)` | `(None, None)` | PASS |
| smallest, 'Japan': output.txt | `smallest` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | `'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'` | PASS |

## unittest output

```
test_a_kept_exception_does_not_change_a_later_valid_report (UnivRankingFailureTest.FailureTests.test_a_kept_exception_does_not_change_a_later_valid_report) ... FAIL
test_empty_files_reach_the_same_line (UnivRankingFailureTest.FailureTests.test_empty_files_reach_the_same_line) ... FAIL
test_ordinary_input_country_typed_in_lower_case (UnivRankingFailureTest.FailureTests.test_ordinary_input_country_typed_in_lower_case) ... FAIL
test_smallest_input_country_not_in_the_file (UnivRankingFailureTest.FailureTests.test_smallest_input_country_not_in_the_file) ... FAIL
test_each_precondition_is_set_up_by_a_source_line (UnivRankingFailureTest.PreconditionTests.test_each_precondition_is_set_up_by_a_source_line) ... ok
test_loading_the_file_stops_at_its_prompt (UnivRankingFailureTest.PreconditionTests.test_loading_the_file_stops_at_its_prompt) ... ok
test_ordinary_input (UnivRankingFailureTest.SuccessTests.test_ordinary_input) ... ok
test_smallest_input (UnivRankingFailureTest.SuccessTests.test_smallest_input) ... ok

======================================================================
FAIL: test_a_kept_exception_does_not_change_a_later_valid_report (UnivRankingFailureTest.FailureTests.test_a_kept_exception_does_not_change_a_later_valid_report)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 366, in test_a_kept_exception_does_not_change_a_later_valid_report
    self.check("kept exception: the same report after the caller lets go of the "
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               "earlier exception", given, SMALLEST_REPORT, after)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 264, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'Tota[23 chars]s => 1\nAvailable countries => Japan\nAvailabl[376 chars]yo\n' != 'Tota[23 chars]s => 6\nAvailable countries => USA, Japan, Uni[376 chars]yo\n'
Diff is 709 characters long. Set self.maxDiff to None to see it. : kept exception: the same report after the caller lets go of the earlier exception: expected 'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\nAt international rank => 1 the university name is => University of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n', actual 'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\nsity of Tokyo\nAt national rank => 1 the university name is => University of Tokyo\nThe average score => 90.0%\nThe relative score to the top university in Asia is => (90.0 / 90.0) x 100% = 100.0%\nThe capital is => Tokyo\nThe universities that contain the capital name => \n#1 University of Tokyo\n'

======================================================================
FAIL: test_empty_files_reach_the_same_line (UnivRankingFailureTest.FailureTests.test_empty_files_reach_the_same_line)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 334, in test_empty_files_reach_the_same_line
    self.run_failure("empty files")
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 324, in run_failure
    self.check(name + ": output.txt while the caller still holds the exception",
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               given, case["partial report"], held)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 264, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'Total number of Universities => 0\nAvaila[41 chars]> \n' != ''
- Total number of Universities => 0
- Available countries => 
- Available Continents => 
 : empty files: output.txt while the caller still holds the exception: expected 'Total number of Universities => 0\nAvailable countries => \nAvailable Continents => \n', actual ''

======================================================================
FAIL: test_ordinary_input_country_typed_in_lower_case (UnivRankingFailureTest.FailureTests.test_ordinary_input_country_typed_in_lower_case)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 331, in test_ordinary_input_country_typed_in_lower_case
    self.run_failure("ordinary")
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 324, in run_failure
    self.check(name + ": output.txt while the caller still holds the exception",
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               given, case["partial report"], held)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 264, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'Total number of Universities => 6\nAvaila[109 chars]ca\n' != ''
- Total number of Universities => 6
- Available countries => USA, Japan, United Kingdom, Egypt
- Available Continents => North America, Asia, Europe, Africa
 : ordinary: output.txt while the caller still holds the exception: expected 'Total number of Universities => 6\nAvailable countries => USA, Japan, United Kingdom, Egypt\nAvailable Continents => North America, Asia, Europe, Africa\n', actual ''

======================================================================
FAIL: test_smallest_input_country_not_in_the_file (UnivRankingFailureTest.FailureTests.test_smallest_input_country_not_in_the_file)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 328, in test_smallest_input_country_not_in_the_file
    self.run_failure("smallest")
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 324, in run_failure
    self.check(name + ": output.txt while the caller still holds the exception",
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               given, case["partial report"], held)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/University Rankings/UnivRankingFailureTest.py", line 264, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'Total number of Universities => 1\nAvaila[50 chars]ia\n' != ''
- Total number of Universities => 1
- Available countries => Japan
- Available Continents => Asia
 : smallest: output.txt while the caller still holds the exception: expected 'Total number of Universities => 1\nAvailable countries => Japan\nAvailable Continents => Asia\n', actual ''

----------------------------------------------------------------------
Ran 8 tests in 0.163s

FAILED (failures=4)
```
