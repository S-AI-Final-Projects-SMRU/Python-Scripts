"""Invariant (property) tests for Profanity Checker/ProfanityChecker.py (task R35-T004).

Run them with:  python3 work/R35-T004/check.py   (from the repository root)

ProfanityChecker.py is a script with no functions: everything runs when the file is
run. It uses a microphone or an audio file, Google's speech service, NLTK data
downloads, a tkinter window, the purgomalum.com web service and VADER. The tests
replace each of these with a small fake that the test controls, then run the real
script file with runpy inside a fresh temporary folder (the script writes
profanitycheckeroutput.csv into the current folder). Nothing touches the network,
the microphone or the screen, and no third-party package is needed.

The invariant under test (also written next to the code in ProfanityChecker.py):

    The sentiment label depends only on VADER's compound score c (-1 to 1) and
    follows five ordered bands:
        Very Negative   c < -0.5
        Negative        -0.5 <= c < 0
        Neutral         c == 0
        Positive        0 < c <= 0.5
        Very Positive   c > 0.5
    So a higher score never gets a lower label, and -c always gets the mirror label
    of c. Every run prints that label and appends it, with the same text and scores,
    to profanitycheckeroutput.csv as one header row and then one data row, without
    changing the rows already in the file.

The property is checked on 120 cases from a seeded generator (SEED below), so every
run, on any computer, uses exactly the same cases. Each case runs three times, each
in a fresh folder: as given, again (the same input must give the same result) and
mirrored (compound score negated, pos and neg swapped). A failure is shrunk to the
smallest failing example.

BrokenInvariantTests shows the checks have teeth: it breaks the invariant on purpose
in a temporary copy of the script (one small change at a time) and checks that the
property fails with the smallest failing example predicted by hand. The real
ProfanityChecker.py is never changed by the tests.

All literal inputs and expected values below were written by hand from reading the
source, before the source was edited.
"""
import copy
import csv
import io
import os
import random
import runpy
import sys
import tempfile
import types
import unittest
import urllib.parse
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "ProfanityChecker.py")
CSV_NAME = "profanitycheckeroutput.csv"

# Filled while the tests run; work/R35-T004/check.py writes them into the evidence file.
REPORT = []            # every check: {check, input, expected, actual, result}
SOURCE_LINES = {}      # precondition -> (file, [line numbers], code)
CASE_TABLE = []        # one row per generated case
BREAK_TABLE = []       # one row per deliberate break of the invariant
SMALLEST_FAILING = {}  # "ProfanityChecker.py" -> smallest failing example, or None

# ---------------------------------------------------------------------------
# Literal values the script uses (copied from the source)
# ---------------------------------------------------------------------------
PROMPT = "Enter 'mic' to record from microphone or 'file' to select a file: "
SERVICE = "https://www.purgomalum.com/service/json?text="
HEADER = ['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score',
          'Neutral Score', 'Compound Score', 'Sentiment Label']
DOWNLOADS = [("nltk.download", "wordnet"), ("nltk.download", "punkt"),
             ("nltk.download", "stopwords")]

# ---------------------------------------------------------------------------
# The fakes' data (the controlled outside world)
# ---------------------------------------------------------------------------
# 36 English stop words, all on NLTK's English stop-word list (checked against the
# list in NLTK 3.10.4's data).
STOP_WORDS = sorted("""i me my we you he she it they is are was were be been a an the and
                       but or to of in on at for with this that so very not too all just""".split())
# WordNet's noun lemmas for the plural words used (checked against NLTK 3.10.4's
# WordNetLemmatizer). Any other word is its own lemma.
LEMMAS = {"cats": "cat", "dogs": "dog", "days": "day", "words": "word",
          "friends": "friend", "movies": "movie", "mice": "mouse", "feet": "foot"}
# The fake purgomalum service stars out these words (it is a test stand-in; the real
# service has its own list).
FAKE_PROFANITY = ["dang", "darn", "heck"]
AUDIO_FILE = "clip.wav"  # what the fake file dialog returns

# The five bands, written as a table of intervals (not as the script's if/elif chain):
# (label, low, low included?, high, high included?)
BANDS = [
    ("Very Negative", -1.0, True, -0.5, False),
    ("Negative", -0.5, True, 0.0, False),
    ("Neutral", 0.0, True, 0.0, True),
    ("Positive", 0.0, False, 0.5, True),
    ("Very Positive", 0.5, False, 1.0, True),
]
RANK = {label: rank for rank, (label, _, _, _, _) in enumerate(BANDS)}
MIRROR = {"Very Negative": "Very Positive", "Negative": "Positive", "Neutral": "Neutral",
          "Positive": "Negative", "Very Positive": "Very Negative"}

# Each precondition: (description, file, exact code, how many lines have it).
PRECONDITIONS = [
    ("NLTK data is downloaded first (faked: no network)",
     "ProfanityChecker.py", "nltk.download('wordnet')", 1),
    ("NLTK data is downloaded first (faked: no network) - punkt",
     "ProfanityChecker.py", "nltk.download('punkt')", 1),
    ("NLTK data is downloaded first (faked: no network) - stopwords",
     "ProfanityChecker.py", "nltk.download('stopwords')", 1),
    ("a hidden tkinter window is created (faked: no screen)",
     "ProfanityChecker.py", "root = tk.Tk()", 1),
    ("a hidden tkinter window is created (faked: no screen) - withdraw",
     "ProfanityChecker.py", "root.withdraw()", 1),
    ("the mode is typed by the user (faked input)",
     "ProfanityChecker.py",
     "mode = input(\"Enter 'mic' to record from microphone or 'file' to select a file: \")", 1),
    ("'mic' records from the microphone",
     "ProfanityChecker.py", "if mode == 'mic':", 1),
    ("'mic' records from the microphone - listen",
     "ProfanityChecker.py", "audio = r.listen(source)", 1),
    ("'file' asks for a file in a dialog and records it",
     "ProfanityChecker.py", "file_path = filedialog.askopenfilename()", 1),
    ("'file' asks for a file in a dialog and records it - record",
     "ProfanityChecker.py", "audio = r.record(source)", 1),
    ("the transcript comes from Google Speech Recognition (faked)",
     "ProfanityChecker.py", "text = r.recognize_google(audio)", 2),
    ("stop words are NLTK's English list",
     "ProfanityChecker.py", "stop_words = set(stopwords.words('english'))", 1),
    ("the transcript is split into tokens",
     "ProfanityChecker.py", "tokens = word_tokenize(text)", 1),
    ("tokens are lowercased, stop words dropped, the rest lemmatized, order kept",
     "ProfanityChecker.py",
     "filtered_tokens = [lemmatizer.lemmatize(w.lower()) for w in tokens "
     "if not w.lower() in stop_words]", 1),
    ("the filtered text is the tokens joined by single spaces",
     "ProfanityChecker.py", "filtered_text = ' '.join(filtered_tokens)", 1),
    ("the filtered text is sent to purgomalum.com (faked service)",
     "ProfanityChecker.py",
     'response = requests.get("https://www.purgomalum.com/service/json?text=" + filtered_text)', 1),
    ("profanity is reported when the service changed the filtered text",
     "ProfanityChecker.py", "if result['result'] == filtered_text:", 1),
    ("sentiment is scored on the original transcript (faked VADER)",
     "ProfanityChecker.py", "sentiment_scores = analyzer.polarity_scores(text)", 1),
    ("scores are printed in the analyzer's key order",
     "ProfanityChecker.py", "for key, value in sentiment_scores.items():", 1),
    ("band: c > 0.5 is Very Positive",
     "ProfanityChecker.py", "if sentiment_scores['compound'] > 0.5:", 1),
    ("band: 0 < c <= 0.5 is Positive",
     "ProfanityChecker.py", "elif sentiment_scores['compound'] > 0:", 1),
    ("band: c == 0 is Neutral",
     "ProfanityChecker.py", "elif sentiment_scores['compound'] == 0:", 1),
    ("band: c < -0.5 is Very Negative",
     "ProfanityChecker.py", "elif sentiment_scores['compound'] < -0.5:", 1),
    ("band: anything else (-0.5 <= c < 0) is Negative",
     "ProfanityChecker.py", "sentiment_label = 'Negative'", 1),
    ("the CSV is opened for appending, in the current folder",
     "ProfanityChecker.py", "with open('profanitycheckeroutput.csv', 'a', newline='') as file:", 1),
    ("every run writes the header row",
     "ProfanityChecker.py",
     "writer.writerow(['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', "
     "'Neutral Score', 'Compound Score', 'Sentiment Label'])", 1),
    ("then the data row, in this column order",
     "ProfanityChecker.py",
     "writer.writerow([text, filtered_text, sentiment_scores['pos'], sentiment_scores['neg'], "
     "sentiment_scores['neu'], sentiment_scores['compound'], sentiment_label])", 1),
]


# ---------------------------------------------------------------------------
# The fake outside world
# ---------------------------------------------------------------------------
def fake_purgomalum(url):
    """The fake web service: reads ?text= like a web server does, stars out FAKE_PROFANITY."""
    parts = urllib.parse.urlsplit(url)
    if "%s://%s%s?" % (parts.scheme, parts.netloc, parts.path) != SERVICE[:-len("text=")]:
        raise AssertionError("unexpected URL: %r" % url)
    text = urllib.parse.parse_qs(parts.query, keep_blank_values=True).get("text", [""])[0]
    return {"result": " ".join("*" * len(w) if w in FAKE_PROFANITY else w
                               for w in text.split(" "))}


class FakeWorld:
    """Everything outside the script, under test control. Records each outside call."""

    def __init__(self, mode, transcript, scores):
        self.mode = mode
        self.transcript = transcript
        self.scores = scores
        self.calls = []

    def input(self, prompt=""):
        self.calls.append(("input", prompt))
        return self.mode

    def modules(self):
        world, calls = self, self.calls

        class Source:  # sr.Microphone() and sr.AudioFile(path)
            def __init__(self, name="microphone"):
                self.name = name

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        class Recognizer:
            def listen(self, source):
                calls.append(("listen", source.name))
                return "audio"

            def record(self, source):
                calls.append(("record", source.name))
                return "audio"

            def recognize_google(self, audio):
                calls.append(("recognize_google",))
                return world.transcript

        sr = types.ModuleType("speech_recognition")
        sr.Recognizer, sr.Microphone, sr.AudioFile = Recognizer, Source, Source
        sr.UnknownValueError = type("UnknownValueError", (Exception,), {})
        sr.RequestError = type("RequestError", (Exception,), {})

        class Response:
            def __init__(self, data):
                self.data = data

            def json(self):
                return dict(self.data)

        def get(url):
            calls.append(("requests.get", url))
            return Response(fake_purgomalum(url))

        requests = types.ModuleType("requests")
        requests.get = get

        def download(name):
            calls.append(("nltk.download", name))
            return True

        class WordNetLemmatizer:
            def lemmatize(self, word, pos="n"):
                return LEMMAS.get(word, word)

        def words(language):
            if language != "english":
                raise AssertionError("unexpected language %r" % language)
            return list(STOP_WORDS)

        nltk = types.ModuleType("nltk")
        tokenize = types.ModuleType("nltk.tokenize")
        corpus = types.ModuleType("nltk.corpus")
        stem = types.ModuleType("nltk.stem")
        nltk.download = download
        # On the generated inputs (letter-only words and "I", single spaces) NLTK's
        # word_tokenize gives the same tokens as str.split.
        tokenize.word_tokenize = lambda text: text.split()
        corpus.stopwords = types.SimpleNamespace(words=words)
        stem.WordNetLemmatizer = WordNetLemmatizer
        nltk.tokenize, nltk.corpus, nltk.stem = tokenize, corpus, stem

        class SentimentIntensityAnalyzer:
            def polarity_scores(self, text):
                calls.append(("polarity_scores", text))
                return dict(world.scores)  # same key order as VADER: neg, neu, pos, compound

        vader_package = types.ModuleType("vaderSentiment")
        vader = types.ModuleType("vaderSentiment.vaderSentiment")
        vader.SentimentIntensityAnalyzer = SentimentIntensityAnalyzer
        vader_package.vaderSentiment = vader

        class Tk:
            def __init__(self):
                calls.append(("tkinter.Tk",))

            def withdraw(self):
                calls.append(("Tk.withdraw",))

        def askopenfilename():
            calls.append(("filedialog.askopenfilename",))
            return AUDIO_FILE

        tkinter = types.ModuleType("tkinter")
        filedialog = types.ModuleType("tkinter.filedialog")
        filedialog.askopenfilename = askopenfilename
        tkinter.Tk, tkinter.filedialog = Tk, filedialog

        return {"speech_recognition": sr, "requests": requests, "nltk": nltk,
                "nltk.tokenize": tokenize, "nltk.corpus": corpus, "nltk.stem": stem,
                "vaderSentiment": vader_package, "vaderSentiment.vaderSentiment": vader,
                "tkinter": tkinter, "tkinter.filedialog": filedialog}


def prior_rows(count):
    """Rows already in the CSV from `count` earlier runs."""
    rows = []
    for k in range(1, count + 1):
        earlier = "earlier run %d" % k
        rows += [HEADER, [earlier, earlier, "0.0", "0.0", "1.0", "0.0", "Neutral"]]
    return rows


def run_script(case, script=SCRIPT):
    """Run the script once, in a fresh temporary folder, with every outside thing faked."""
    before = copy.deepcopy(case)
    world = FakeWorld(case["mode"], case["text"], case["scores"])
    out = io.StringIO()
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        csv_path = os.path.join(folder, CSV_NAME)
        if case["prior_runs"]:
            with open(csv_path, "w", newline="") as f:
                csv.writer(f).writerows(prior_rows(case["prior_runs"]))
        os.chdir(folder)
        try:
            with mock.patch.dict(sys.modules, world.modules()), \
                    mock.patch("builtins.input", world.input), redirect_stdout(out):
                runpy.run_path(script, run_name="__main__")
            outcome = "finished"
        except Exception as error:
            outcome = "raised %s: %s" % (type(error).__name__, error)
        finally:
            os.chdir(old_cwd)
        rows = None
        if os.path.exists(csv_path):
            with open(csv_path, newline="") as f:
                rows = list(csv.reader(f))
        files = sorted(os.listdir(folder))
    printed = out.getvalue().split("\n")
    if printed[-1] == "":
        printed.pop()
    return {"outcome": outcome, "printed": printed, "calls": world.calls, "csv rows": rows,
            "files": files, "inputs unchanged": case == before}


# ---------------------------------------------------------------------------
# The reference: what a run must look like, worked out from the rules above
# ---------------------------------------------------------------------------
def band(c):
    """The label for compound score c, read from the BANDS table."""
    found = [label for label, low, low_in, high, high_in in BANDS
             if (low < c or (low_in and c == low)) and (c < high or (high_in and c == high))]
    if len(found) != 1:  # the bands cover -1..1 with no gap and no overlap
        raise AssertionError("score %r is in %d bands" % (c, len(found)))
    return found[0]


def filtered_text_of(text):
    kept = [w.lower() for w in text.split(" ") if w.lower() not in STOP_WORDS]
    return " ".join(LEMMAS.get(w, w) for w in kept)


def expected_run(case):
    text, scores = case["text"], case["scores"]
    filtered = filtered_text_of(text)
    censored = fake_purgomalum(SERVICE + filtered)["result"]
    label = band(scores["compound"])
    if case["mode"] == "mic":
        calls_in, printed = [("listen", "microphone")], ["Say something!", "You said: " + text]
    else:
        calls_in = [("filedialog.askopenfilename",), ("record", AUDIO_FILE)]
        printed = ["Selected file: " + AUDIO_FILE, "Transcription: " + text]
    if censored == filtered:
        printed += ["No profanity detected!"]
    else:
        printed += ["Profanity detected!", "Censored text: " + censored]
    printed += ["", "Sentiment Scores:"]
    printed += ["%s :  %s" % (key, scores[key]) for key in ("neg", "neu", "pos", "compound")]
    printed += ["", "Sentiment Label: " + label]
    data_row = [text, filtered] + [str(scores[k]) for k in ("pos", "neg", "neu", "compound")]
    return {
        "outcome": "finished",
        "printed": printed,
        "calls": DOWNLOADS + [("tkinter.Tk",), ("Tk.withdraw",), ("input", PROMPT)] + calls_in
                 + [("recognize_google",), ("requests.get", SERVICE + filtered),
                    ("polarity_scores", text)],
        "csv rows": prior_rows(case["prior_runs"]) + [HEADER, data_row + [label]],
        "files": [CSV_NAME],
        "inputs unchanged": True,
    }


def printed_label(run):
    labels = [line[len("Sentiment Label: "):] for line in run["printed"]
              if line.startswith("Sentiment Label: ")]
    return labels[-1] if labels else None


def saved_label(run):
    return run["csv rows"][-1][-1] if run["csv rows"] else None


# ---------------------------------------------------------------------------
# The seeded generator (only valid inputs) and the shrinker
# ---------------------------------------------------------------------------
SEED = 2026
N_CASES = 120
MODES = ["mic", "file"]
CONTENT_WORDS = ["hello", "think", "love", "hate", "great", "good", "bad", "sad", "happy",
                 "today", "really", "cat", "cats", "dog", "dogs", "day", "days", "movie",
                 "movies", "friend", "friends", "word", "words", "mice", "feet"]
STOP_WORDS_USED = ["i", "my", "the", "a", "is", "are", "was", "so", "very", "not", "this",
                   "that", "it", "and", "to"]
VOCABULARY = CONTENT_WORDS + STOP_WORDS_USED + FAKE_PROFANITY + ["I"]
# Scores right at and next to each band edge; each is used once, then scores are random.
EDGE_SCORES = [-1.0, -0.5001, -0.5, -0.4999, -0.0001, 0.0, 0.0001, 0.4999, 0.5, 0.5001, 1.0]
# One readable small case, kept first (its scores are VADER's real scores for this text).
READABLE_CASE = {"mode": "mic", "text": "hello my friends",
                 "scores": {"neg": 0.0, "neu": 0.392, "pos": 0.608, "compound": 0.4767},
                 "prior_runs": 0}


def random_scores(rng, c):
    """VADER-shaped scores for compound c: neg, neu, pos in thousandths adding up to 1,
    pos > 0 when c > 0, neg > 0 when c < 0, and pos == neg == 0 when c == 0."""
    if c == 0:
        return {"neg": 0.0, "neu": 1.0, "pos": 0.0, "compound": 0.0}
    main = rng.randint(1, 1000)
    other = rng.randint(0, min(main, 1000 - main))
    pos, neg = (main, other) if c > 0 else (other, main)
    return {"neg": neg / 1000, "neu": (1000 - pos - neg) / 1000, "pos": pos / 1000,
            "compound": c}


def generate(seed=SEED, count=N_CASES):
    """`count` valid cases from a fixed seed: the readable case, one case per edge score,
    then random scores rounded to 4 decimals like VADER's."""
    rng = random.Random(seed)
    cases = [copy.deepcopy(READABLE_CASE)]
    while len(cases) < count:
        edge = len(cases) - 1
        if edge < len(EDGE_SCORES):
            c = EDGE_SCORES[edge]
        else:
            c = round(rng.uniform(-1.0, 1.0), 4) + 0.0  # + 0.0 turns -0.0 into 0.0
        words = [rng.choice(VOCABULARY) for _ in range(rng.randint(1, 8))]
        cases.append({"mode": rng.choice(MODES), "text": " ".join(words),
                      "scores": random_scores(rng, c), "prior_runs": rng.randint(0, 2)})
    return cases


def thousandths(x):
    return abs(x * 1000 - round(x * 1000)) < 1e-9


def outside_domain(case):
    """Why a case is not a valid input (empty list = valid). The script's real input is a
    mode the user types ('mic' or 'file'), a transcript Google returns (one or more
    lowercase words and "I", single spaces), VADER's scores, and the CSV left by earlier runs.
    Other modes, a failed recognition and symbols that would need URL-escaping are left out:
    the script does not define what happens then (`text` is never set)."""
    problems = []
    s = case["scores"]
    words = case["text"].split(" ")
    if case["mode"] not in MODES:
        problems.append("mode")
    if not words or any(w not in VOCABULARY for w in words):
        problems.append("text")
    if list(s) != ["neg", "neu", "pos", "compound"]:
        problems.append("score keys")
    elif not (all(0 <= s[k] <= 1 and thousandths(s[k]) for k in ("neg", "neu", "pos"))
              and round((s["neg"] + s["neu"] + s["pos"]) * 1000) == 1000):
        problems.append("neg/neu/pos")
    elif not (-1 <= s["compound"] <= 1 and round(s["compound"], 4) == s["compound"]
              and str(s["compound"]) != "-0.0"):
        problems.append("compound")
    elif not ((s["compound"] > 0 and s["pos"] > 0) or (s["compound"] < 0 and s["neg"] > 0)
              or (s["compound"] == 0 and s["pos"] == s["neg"])):
        problems.append("compound sign vs pos/neg")
    if case["prior_runs"] not in (0, 1, 2):
        problems.append("prior_runs")
    return problems


def mirror(case):
    s = case["scores"]
    c = -s["compound"] + 0.0
    return dict(case, scores={"neg": s["pos"], "neu": s["neu"], "pos": s["neg"], "compound": c})


def broken_parts(case, script=SCRIPT):
    """Run one case as given, again, and mirrored. Return the parts of the invariant it
    breaks as (part, expected, actual), plus the labels seen. [] means the invariant holds."""
    c = case["scores"]["compound"]
    flipped_case = mirror(case)
    first, again, flipped = run_script(case, script), run_script(case, script), \
        run_script(flipped_case, script)
    parts = [
        ("the label is the band of the compound score", band(c), printed_label(first)),
        ("-c gets the mirror label", MIRROR[band(c)], printed_label(flipped)),
        ("the saved label is the printed label", printed_label(first), saved_label(first)),
        ("the same input in a fresh folder gives the same result", first, again),
        ("the run matches the reference (prints, calls, CSV rows, files)",
         expected_run(case), first),
        ("the mirrored run matches the reference", expected_run(flipped_case), flipped),
    ]
    return [p for p in parts if p[1] != p[2]], (printed_label(first), printed_label(flipped))


def decimals(x):
    return len(repr(float(x)).split(".")[1].rstrip("0"))


def size(case):
    """Smaller is simpler: fewer words, the text "hello", a score with fewer decimals and
    closer to 0 (positive before negative), the plain scores for it, 'mic', fewer earlier
    CSV rows."""
    c = case["scores"]["compound"]
    return (len(case["text"].split(" ")), case["text"] != "hello", decimals(c), abs(c), c < 0,
            case["scores"] != simple_scores(c), case["mode"] != "mic", case["prior_runs"],
            len(case["text"]))


def simple_scores(c):
    if c == 0:
        return {"neg": 0.0, "neu": 1.0, "pos": 0.0, "compound": 0.0}
    if c > 0:
        return {"neg": 0.0, "neu": 0.5, "pos": 0.5, "compound": c}
    return {"neg": 0.5, "neu": 0.5, "pos": 0.0, "compound": c}


# Simple scores to try when shrinking: every score with at most 2 decimals, simplest first.
SIMPLE_COMPOUNDS = sorted({round(k / 100, 2) + 0.0 for k in range(-100, 101)},
                          key=lambda c: (decimals(c), abs(c), c < 0))


def simpler_versions(case):
    words = case["text"].split(" ")
    texts = ["hello"] + words + [" ".join(words[:i] + words[i + 1:]) for i in range(len(words))]
    for text in texts:
        if text:
            yield dict(case, text=text)
    yield dict(case, mode="mic")
    for count in range(case["prior_runs"]):
        yield dict(case, prior_runs=count)
    for c in SIMPLE_COMPOUNDS:
        yield dict(case, scores=simple_scores(c))


def shrink(case, script=SCRIPT):
    """Greedy shrinking: keep taking a simpler version that still breaks the invariant."""
    current = case
    improved = True
    while improved:
        improved = False
        for candidate in simpler_versions(current):
            if size(candidate) < size(current) and broken_parts(candidate, script)[0]:
                current, improved = candidate, True
                break
    return current


def check_property(cases, script=SCRIPT, table=None):
    """Run every case. Return (number of failing cases, smallest failing example or None,
    the first broken part of that example or None, monotone?)."""
    failing, seen = [], []
    for number, case in enumerate(cases, start=1):
        broken, (label, mirror_label) = broken_parts(case, script)
        c = case["scores"]["compound"]
        seen += [(c, label), (mirror(case)["scores"]["compound"], mirror_label)]
        if broken:
            failing.append(case)
        if table is not None:
            table.append({"case": number, "mode": case["mode"], "text": case["text"],
                          "compound": c, "prior_runs": case["prior_runs"],
                          "filtered text": filtered_text_of(case["text"]),
                          "expected label": band(c), "actual label": label,
                          "expected mirror": MIRROR[band(c)], "actual mirror": mirror_label,
                          "result": "FAIL" if broken else "PASS"})
    ranks = [RANK.get(label, -1) for _, label in sorted(seen, key=lambda pair: pair[0])]
    monotone = all(a <= b for a, b in zip(ranks, ranks[1:]))
    if not failing:
        return 0, None, None, monotone
    smallest = shrink(min(failing, key=size), script)
    return len(failing), smallest, broken_parts(smallest, script)[0][0][0], monotone


CASES = generate()


# ---------------------------------------------------------------------------
# Fixtures with literal expected values (written out in full, not via the reference)
# ---------------------------------------------------------------------------
# Smallest valid input: 'mic', a one-word transcript, VADER's real scores for "hi",
# no CSV file yet.
SMALLEST = {"mode": "mic", "text": "hi",
            "scores": {"neg": 0.0, "neu": 1.0, "pos": 0.0, "compound": 0.0}, "prior_runs": 0}
SMALLEST_EXPECTED = {
    "outcome": "finished",
    "printed": ["Say something!", "You said: hi", "No profanity detected!",
                "", "Sentiment Scores:", "neg :  0.0", "neu :  1.0", "pos :  0.0",
                "compound :  0.0", "", "Sentiment Label: Neutral"],
    "calls": [("nltk.download", "wordnet"), ("nltk.download", "punkt"),
              ("nltk.download", "stopwords"), ("tkinter.Tk",), ("Tk.withdraw",),
              ("input", "Enter 'mic' to record from microphone or 'file' to select a file: "),
              ("listen", "microphone"), ("recognize_google",),
              ("requests.get", "https://www.purgomalum.com/service/json?text=hi"),
              ("polarity_scores", "hi")],
    "csv rows": [['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score',
                  'Neutral Score', 'Compound Score', 'Sentiment Label'],
                 ["hi", "hi", "0.0", "0.0", "1.0", "0.0", "Neutral"]],
    "files": ["profanitycheckeroutput.csv"],
    "inputs unchanged": True,
}
# Ordinary input: 'file', a sentence with "I", stop words, a plural and a word the fake
# service stars out; VADER's real scores for it; one earlier run already in the CSV.
# Filtered by hand: I(stop) think the(stop) cats->cat are(stop) darn happy today.
ORDINARY = {"mode": "file", "text": "I think the cats are darn happy today",
            "scores": {"neg": 0.0, "neu": 0.654, "pos": 0.346, "compound": 0.5719},
            "prior_runs": 1}
ORDINARY_EXPECTED = {
    "outcome": "finished",
    "printed": ["Selected file: clip.wav", "Transcription: I think the cats are darn happy today",
                "Profanity detected!", "Censored text: think cat **** happy today",
                "", "Sentiment Scores:", "neg :  0.0", "neu :  0.654", "pos :  0.346",
                "compound :  0.5719", "", "Sentiment Label: Very Positive"],
    "calls": [("nltk.download", "wordnet"), ("nltk.download", "punkt"),
              ("nltk.download", "stopwords"), ("tkinter.Tk",), ("Tk.withdraw",),
              ("input", "Enter 'mic' to record from microphone or 'file' to select a file: "),
              ("filedialog.askopenfilename",), ("record", "clip.wav"), ("recognize_google",),
              ("requests.get",
               "https://www.purgomalum.com/service/json?text=think cat darn happy today"),
              ("polarity_scores", "I think the cats are darn happy today")],
    "csv rows": [['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score',
                  'Neutral Score', 'Compound Score', 'Sentiment Label'],
                 ["earlier run 1", "earlier run 1", "0.0", "0.0", "1.0", "0.0", "Neutral"],
                 ['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score',
                  'Neutral Score', 'Compound Score', 'Sentiment Label'],
                 ["I think the cats are darn happy today", "think cat darn happy today",
                  "0.346", "0.0", "0.654", "0.5719", "Very Positive"]],
    "files": ["profanitycheckeroutput.csv"],
    "inputs unchanged": True,
}

# Deliberate breaks of the invariant, each made in a temporary copy of the script:
# (name, exact code in the script, replacement, smallest failing example and the first
#  part it breaks - both predicted by hand).
BREAKS = [
    ("edge 0.5 moved into Very Positive",
     "if sentiment_scores['compound'] > 0.5:", "if sentiment_scores['compound'] >= 0.5:",
     {"mode": "mic", "text": "hello", "prior_runs": 0,
      "scores": {"neg": 0.0, "neu": 0.5, "pos": 0.5, "compound": 0.5}},
     "the label is the band of the compound score"),
    ("0 moved into Positive",
     "elif sentiment_scores['compound'] > 0:", "elif sentiment_scores['compound'] >= 0:",
     {"mode": "mic", "text": "hello", "prior_runs": 0,
      "scores": {"neg": 0.0, "neu": 1.0, "pos": 0.0, "compound": 0.0}},
     "the label is the band of the compound score"),
    ("Very Negative labelled Negative",
     "sentiment_label = 'Very Negative'", "sentiment_label = 'Negative'",
     {"mode": "mic", "text": "hello", "prior_runs": 0,
      "scores": {"neg": 0.0, "neu": 0.5, "pos": 0.5, "compound": 1.0}},
     "-c gets the mirror label"),
    ("CSV overwritten instead of appended",
     "with open('profanitycheckeroutput.csv', 'a', newline='') as file:",
     "with open('profanitycheckeroutput.csv', 'w', newline='') as file:",
     {"mode": "mic", "text": "hello", "prior_runs": 1,
      "scores": {"neg": 0.0, "neu": 1.0, "pos": 0.0, "compound": 0.0}},
     "the run matches the reference (prints, calls, CSV rows, files)"),
]


class InvariantTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({"check": name, "input": given, "expected": expected, "actual": actual,
                       "result": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))


class PreconditionTests(InvariantTest):
    """Each precondition is named together with the source line(s) that set it up."""

    def test_each_precondition_is_set_up_by_its_source_lines(self):
        with open(SCRIPT) as f:
            lines = [line.strip() for line in f.read().splitlines()]
        for description, filename, code, count in PRECONDITIONS:
            found = [n for n, line in enumerate(lines, start=1) if line == code]
            SOURCE_LINES[description] = (filename, found, code)
            self.check("precondition: " + description, code, count, len(found))


class FixtureTests(InvariantTest):
    """The invariant on two understandable examples, with every expected value written out."""

    def test_smallest_input(self):
        actual = run_script(SMALLEST)
        for key in SMALLEST_EXPECTED:
            self.check("smallest input: " + key, SMALLEST, SMALLEST_EXPECTED[key], actual[key])

    def test_ordinary_input(self):
        actual = run_script(ORDINARY)
        for key in ORDINARY_EXPECTED:
            self.check("ordinary input: " + key, ORDINARY, ORDINARY_EXPECTED[key], actual[key])

    def test_bands_table_at_the_edges(self):
        # Worked out by hand from the source's comparisons, edge by edge.
        given = [-1.0, -0.5001, -0.5, -0.0001, 0.0, 0.0001, 0.5, 0.5001, 1.0]
        self.check("band table at the edges", given,
                   ["Very Negative", "Very Negative", "Negative", "Negative", "Neutral",
                    "Positive", "Positive", "Very Positive", "Very Positive"],
                   [band(c) for c in given])


class GeneratorTests(InvariantTest):
    """The generator: fixed seed, at least 100 cases, only valid inputs, real coverage."""

    def test_generator(self):
        self.check("generator: number of cases", "SEED=%d" % SEED, 120, len(CASES))
        self.check("generator: the same seed gives the same cases", "SEED=%d" % SEED,
                   True, generate(SEED) == CASES)
        self.check("generator: first case is the readable small case", "case 1",
                   READABLE_CASE, CASES[0])
        self.check("generator: cases outside the input domain", "all cases", [],
                   [(n, outside_domain(c)) for n, c in enumerate(CASES, 1) if outside_domain(c)])
        compounds = [c["scores"]["compound"] for c in CASES]
        self.check("generator: every edge score is used", EDGE_SCORES, True,
                   all(e in compounds for e in EDGE_SCORES))
        self.check("coverage: labels", "all cases", sorted(RANK),
                   sorted({band(c) for c in compounds}))
        self.check("coverage: modes", "all cases", MODES,
                   sorted({c["mode"] for c in CASES}, key=MODES.index))
        self.check("coverage: earlier CSV runs", "all cases", [0, 1, 2],
                   sorted({c["prior_runs"] for c in CASES}))
        censored = [c for c in CASES if fake_purgomalum(SERVICE + filtered_text_of(c["text"]))
                    ["result"] != filtered_text_of(c["text"])]
        self.check("coverage: cases with and without profanity", "all cases", [True, True],
                   [bool(censored), len(censored) < len(CASES)])
        self.check("coverage: a transcript made only of stop words", "all cases", True,
                   any(filtered_text_of(c["text"]) == "" for c in CASES))


class PropertyTests(InvariantTest):
    """The invariant on the 120 seeded cases (each run as given, again, and mirrored)."""

    def test_invariant_holds_on_every_seeded_case(self):
        del CASE_TABLE[:]
        failing, smallest, part, monotone = check_property(CASES, SCRIPT, CASE_TABLE)
        SMALLEST_FAILING["ProfanityChecker.py"] = smallest
        given = "%d cases, SEED=%d" % (len(CASES), SEED)
        self.check("property: labels never go down as the score goes up", given, True, monotone)
        self.check("property: smallest failing example", given, None,
                   None if smallest is None else (smallest, part))
        self.check("property: cases breaking the invariant", given, 0, failing)


class BrokenInvariantTests(InvariantTest):
    """Break the invariant on purpose in a temporary copy: the property must catch it."""

    def test_each_deliberate_break_is_caught_with_its_smallest_example(self):
        with open(SCRIPT) as f:
            source = f.read()
        del BREAK_TABLE[:]
        for name, old, new, expected_smallest, expected_part in BREAKS:
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                self.check("break '%s': code found once" % name, old, 1, source.count(old))
                copy_path = os.path.join(folder, "ProfanityChecker.py")
                with open(copy_path, "w") as f:
                    f.write(source.replace(old, new))
                failing, smallest, part, monotone = check_property(CASES, copy_path)
                BREAK_TABLE.append({"break": name, "from": old, "to": new,
                                    "failing cases": failing, "smallest failing example":
                                    smallest, "first broken part": part})
                self.check("break '%s': caught" % name, new, True, failing > 0)
                self.check("break '%s': smallest failing example" % name, new,
                           (expected_smallest, expected_part), (smallest, part))
        with open(SCRIPT) as f:
            self.check("the real script is unchanged by the tests", SCRIPT, source, f.read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
