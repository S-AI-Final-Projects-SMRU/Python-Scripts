# R35-T004 evidence: Profanity Checker invariant (property) tests

- Run: final, after the invariant was documented in ProfanityChecker.py
- Command: `python3 work/R35-T004/check.py`
- Date (UTC): 2026-12-09 09:39:26
- Tests run: 7, passed: 7, failures: 0, errors: 0 -> **PASS**

## Tool versions

| tool | version |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1422-x86_64-with-glibc2.39 |
| third-party packages | none needed (speech_recognition, requests, nltk, vaderSentiment and tkinter are replaced by fakes) |

## The invariant

```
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
```

## Preconditions and the source lines that set each one up

| precondition | source line(s) | code |
|---|---|---|
| NLTK data is downloaded first (faked: no network) | ProfanityChecker.py:L12 | `nltk.download('wordnet')` |
| NLTK data is downloaded first (faked: no network) - punkt | ProfanityChecker.py:L14 | `nltk.download('punkt')` |
| NLTK data is downloaded first (faked: no network) - stopwords | ProfanityChecker.py:L15 | `nltk.download('stopwords')` |
| a hidden tkinter window is created (faked: no screen) | ProfanityChecker.py:L21 | `root = tk.Tk()` |
| a hidden tkinter window is created (faked: no screen) - withdraw | ProfanityChecker.py:L22 | `root.withdraw()` |
| the mode is typed by the user (faked input) | ProfanityChecker.py:L23 | `mode = input("Enter 'mic' to record from microphone or 'file' to select a file: ")` |
| 'mic' records from the microphone | ProfanityChecker.py:L25 | `if mode == 'mic':` |
| 'mic' records from the microphone - listen | ProfanityChecker.py:L29 | `audio = r.listen(source)` |
| 'file' asks for a file in a dialog and records it | ProfanityChecker.py:L43 | `file_path = filedialog.askopenfilename()` |
| 'file' asks for a file in a dialog and records it - record | ProfanityChecker.py:L48 | `audio = r.record(source)` |
| the transcript comes from Google Speech Recognition (faked) | ProfanityChecker.py:L33, ProfanityChecker.py:L52 | `text = r.recognize_google(audio)` |
| stop words are NLTK's English list | ProfanityChecker.py:L65 | `stop_words = set(stopwords.words('english'))` |
| the transcript is split into tokens | ProfanityChecker.py:L67 | `tokens = word_tokenize(text)` |
| tokens are lowercased, stop words dropped, the rest lemmatized, order kept | ProfanityChecker.py:L68 | `filtered_tokens = [lemmatizer.lemmatize(w.lower()) for w in tokens if not w.lower() in stop_words]` |
| the filtered text is the tokens joined by single spaces | ProfanityChecker.py:L69 | `filtered_text = ' '.join(filtered_tokens)` |
| the filtered text is sent to purgomalum.com (faked service) | ProfanityChecker.py:L72 | `response = requests.get("https://www.purgomalum.com/service/json?text=" + filtered_text)` |
| profanity is reported when the service changed the filtered text | ProfanityChecker.py:L75 | `if result['result'] == filtered_text:` |
| sentiment is scored on the original transcript (faked VADER) | ProfanityChecker.py:L83 | `sentiment_scores = analyzer.polarity_scores(text)` |
| scores are printed in the analyzer's key order | ProfanityChecker.py:L87 | `for key, value in sentiment_scores.items():` |
| band: c > 0.5 is Very Positive | ProfanityChecker.py:L100 | `if sentiment_scores['compound'] > 0.5:` |
| band: 0 < c <= 0.5 is Positive | ProfanityChecker.py:L102 | `elif sentiment_scores['compound'] > 0:` |
| band: c == 0 is Neutral | ProfanityChecker.py:L104 | `elif sentiment_scores['compound'] == 0:` |
| band: c < -0.5 is Very Negative | ProfanityChecker.py:L106 | `elif sentiment_scores['compound'] < -0.5:` |
| band: anything else (-0.5 <= c < 0) is Negative | ProfanityChecker.py:L109 | `sentiment_label = 'Negative'` |
| the CSV is opened for appending, in the current folder | ProfanityChecker.py:L116 | `with open('profanitycheckeroutput.csv', 'a', newline='') as file:` |
| every run writes the header row | ProfanityChecker.py:L119 | `writer.writerow(['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'])` |
| then the data row, in this column order | ProfanityChecker.py:L123 | `writer.writerow([text, filtered_text, sentiment_scores['pos'], sentiment_scores['neg'], sentiment_scores['neu'], sentiment_scores['compound'], sentiment_label])` |

## Inputs (fixtures)

- **smallest**: `{'mode': 'mic', 'text': 'hi', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}`
- **ordinary**: `{'mode': 'file', 'text': 'I think the cats are darn happy today', 'scores': {'neg': 0.0, 'neu': 0.654, 'pos': 0.346, 'compound': 0.5719}, 'prior_runs': 1}`
- Both use VADER's real scores for their text.

Controlled outside world (fakes):

- NLTK stop words (a subset of NLTK's English list): `['a', 'all', 'an', 'and', 'are', 'at', 'be', 'been', 'but', 'for', 'he', 'i', 'in', 'is', 'it', 'just', 'me', 'my', 'not', 'of', 'on', 'or', 'she', 'so', 'that', 'the', 'they', 'this', 'to', 'too', 'very', 'was', 'we', 'were', 'with', 'you']`
- WordNet lemmas for the plurals used: `{'cats': 'cat', 'dogs': 'dog', 'days': 'day', 'words': 'word', 'friends': 'friend', 'movies': 'movie', 'mice': 'mouse', 'feet': 'foot'}`
- tokenizer: `str.split` (the same tokens as NLTK's word_tokenize on these inputs)
- fake purgomalum.com stars out: `['dang', 'darn', 'heck']`
- file dialog returns `clip.wav`; microphone, Google speech, tkinter and nltk.download are recorded, never real
- every run happens in a fresh temporary folder (the CSV is written there)

## Generator

- Seed: `2026`; cases: 120 (case 1 is the readable small case `{'mode': 'mic', 'text': 'hello my friends', 'scores': {'neg': 0.0, 'neu': 0.392, 'pos': 0.608, 'compound': 0.4767}, 'prior_runs': 0}`)
- Cases 2-12 use each edge score once: `[-1.0, -0.5001, -0.5, -0.4999, -0.0001, 0.0, 0.0001, 0.4999, 0.5, 0.5001, 1.0]`; the rest use a random score rounded to 4 decimals
- Mode: `['mic', 'file']`; transcript: 1-8 words from `['hello', 'think', 'love', 'hate', 'great', 'good', 'bad', 'sad', 'happy', 'today', 'really', 'cat', 'cats', 'dog', 'dogs', 'day', 'days', 'movie', 'movies', 'friend', 'friends', 'word', 'words', 'mice', 'feet', 'i', 'my', 'the', 'a', 'is', 'are', 'was', 'so', 'very', 'not', 'this', 'that', 'it', 'and', 'to', 'dang', 'darn', 'heck', 'I']`; earlier CSV runs: 0-2
- Each case runs 3 times, each in a fresh folder: as given, again, and mirrored (score negated, pos and neg swapped)

## The 120 generated cases

| case | mode | transcript | compound | earlier runs | filtered text | expected label | actual label | expected mirror | actual mirror | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | mic | `hello my friends` | 0.4767 | 0 | `hello friend` | Positive | Positive | Negative | Negative | PASS |
| 2 | mic | `friends so` | -1.0 | 2 | `friend` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 3 | mic | `that this was it a day hello` | -0.5001 | 0 | `day hello` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 4 | file | `hello I was I friends dog i days` | -0.5 | 1 | `hello friend dog day` | Negative | Negative | Positive | Positive | PASS |
| 5 | file | `word good` | -0.4999 | 0 | `word good` | Negative | Negative | Positive | Positive | PASS |
| 6 | mic | `think mice mice is the` | -0.0001 | 2 | `think mouse mouse` | Negative | Negative | Positive | Positive | PASS |
| 7 | file | `sad the so and was i very days` | 0.0 | 2 | `sad day` | Neutral | Neutral | Neutral | Neutral | PASS |
| 8 | mic | `so very think that dogs happy hate very` | 0.0001 | 1 | `think dog happy hate` | Positive | Positive | Negative | Negative | PASS |
| 9 | file | `are dogs sad` | 0.4999 | 2 | `dog sad` | Positive | Positive | Negative | Negative | PASS |
| 10 | file | `this i heck friend this` | 0.5 | 1 | `heck friend` | Positive | Positive | Negative | Negative | PASS |
| 11 | mic | `movies movie hello love` | 0.5001 | 1 | `movie movie hello love` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 12 | mic | `mice cats days was is so was the` | 1.0 | 1 | `mouse cat day` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 13 | file | `a so` | -0.0847 | 1 | `` | Negative | Negative | Positive | Positive | PASS |
| 14 | mic | `great darn movie was mice bad cats my` | 0.6849 | 0 | `great darn movie mouse bad cat` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 15 | mic | `to cats` | -0.9996 | 0 | `cat` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 16 | file | `heck dang words today hello` | 0.5037 | 2 | `heck dang word today hello` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 17 | file | `happy not dogs are it happy and so` | 0.5391 | 2 | `happy dog happy` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 18 | file | `it friend so` | -0.6798 | 2 | `friend` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 19 | file | `hello bad feet great hate words darn` | 0.6138 | 0 | `hello bad foot great hate word darn` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 20 | file | `I friend a friends sad was` | 0.0208 | 0 | `friend friend sad` | Positive | Positive | Negative | Negative | PASS |
| 21 | mic | `the to word is` | -0.6922 | 2 | `word` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 22 | mic | `darn cat love darn` | -0.2017 | 2 | `darn cat love darn` | Negative | Negative | Positive | Positive | PASS |
| 23 | mic | `happy` | -0.6229 | 0 | `happy` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 24 | file | `feet movie the` | -0.6792 | 1 | `foot movie` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 25 | file | `cat days is was my movies` | -0.3902 | 2 | `cat day movie` | Negative | Negative | Positive | Positive | PASS |
| 26 | file | `very very` | -0.0359 | 0 | `` | Negative | Negative | Positive | Positive | PASS |
| 27 | file | `is darn` | -0.5373 | 2 | `darn` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 28 | mic | `words` | -0.6351 | 2 | `word` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 29 | mic | `sad to movie this` | 0.1447 | 2 | `sad movie` | Positive | Positive | Negative | Negative | PASS |
| 30 | file | `bad days bad` | -0.4638 | 2 | `bad day bad` | Negative | Negative | Positive | Positive | PASS |
| 31 | file | `cat darn dang bad so friends` | -0.8791 | 1 | `cat darn dang bad friend` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 32 | mic | `days days great` | 0.8636 | 1 | `day day great` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 33 | mic | `hate` | -0.1709 | 1 | `hate` | Negative | Negative | Positive | Positive | PASS |
| 34 | mic | `friends is and dang darn to` | -0.754 | 1 | `friend dang darn` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 35 | file | `the I sad I mice so I days` | 0.2156 | 0 | `sad mouse day` | Positive | Positive | Negative | Negative | PASS |
| 36 | file | `think movies word movies sad friend my` | 0.4708 | 2 | `think movie word movie sad friend` | Positive | Positive | Negative | Negative | PASS |
| 37 | mic | `this hate sad really` | 0.9136 | 0 | `hate sad really` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 38 | file | `think the it happy words` | 0.0452 | 0 | `think happy word` | Positive | Positive | Negative | Negative | PASS |
| 39 | file | `happy cat not think` | 0.5532 | 0 | `happy cat think` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 40 | file | `movie` | -0.5435 | 1 | `movie` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 41 | mic | `cat this` | -0.7227 | 1 | `cat` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 42 | mic | `hate heck hello dang day are` | -0.3186 | 2 | `hate heck hello dang day` | Negative | Negative | Positive | Positive | PASS |
| 43 | file | `i mice dogs` | 0.0172 | 1 | `mouse dog` | Positive | Positive | Negative | Negative | PASS |
| 44 | file | `this are I it friend cats really dang` | -0.2818 | 0 | `friend cat really dang` | Negative | Negative | Positive | Positive | PASS |
| 45 | file | `love dang cat good friend mice not` | 0.9009 | 0 | `love dang cat good friend mouse` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 46 | mic | `that love i feet not` | 0.0668 | 0 | `love foot` | Positive | Positive | Negative | Negative | PASS |
| 47 | mic | `word this days friend love it heck` | -0.8289 | 1 | `word day friend love heck` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 48 | file | `happy feet cats dang hello and` | 0.0823 | 1 | `happy foot cat dang hello` | Positive | Positive | Negative | Negative | PASS |
| 49 | file | `very think cat` | 0.6243 | 0 | `think cat` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 50 | mic | `so heck` | -0.9432 | 0 | `heck` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 51 | mic | `not today and to` | -0.264 | 1 | `today` | Negative | Negative | Positive | Positive | PASS |
| 52 | file | `feet days` | -0.0309 | 1 | `foot day` | Negative | Negative | Positive | Positive | PASS |
| 53 | file | `sad this very day words I is it` | -0.0512 | 0 | `sad day word` | Negative | Negative | Positive | Positive | PASS |
| 54 | file | `days heck dogs really friends` | 0.6168 | 1 | `day heck dog really friend` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 55 | file | `i friends cat cats is dogs words words` | -0.3546 | 0 | `friend cat cat dog word word` | Negative | Negative | Positive | Positive | PASS |
| 56 | mic | `the movie word` | -0.6912 | 1 | `movie word` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 57 | file | `dogs word today this sad` | -0.4728 | 1 | `dog word today sad` | Negative | Negative | Positive | Positive | PASS |
| 58 | file | `think this word I my word bad` | 0.2664 | 2 | `think word word bad` | Positive | Positive | Negative | Negative | PASS |
| 59 | file | `darn word hate i cat hello` | -0.5802 | 1 | `darn word hate cat hello` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 60 | mic | `are are word hello love dogs dang` | -0.7388 | 1 | `word hello love dog dang` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 61 | file | `is so movie to` | -0.9644 | 2 | `movie` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 62 | mic | `bad` | -0.6247 | 1 | `bad` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 63 | file | `friend good that` | -0.5873 | 2 | `friend good` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 64 | file | `bad think movie` | 0.1781 | 2 | `bad think movie` | Positive | Positive | Negative | Negative | PASS |
| 65 | file | `are heck heck word` | 0.4685 | 2 | `heck heck word` | Positive | Positive | Negative | Negative | PASS |
| 66 | file | `friends days love darn was happy think are` | -0.0406 | 0 | `friend day love darn happy think` | Negative | Negative | Positive | Positive | PASS |
| 67 | file | `friend dog it hate my great darn` | -0.2649 | 0 | `friend dog hate great darn` | Negative | Negative | Positive | Positive | PASS |
| 68 | mic | `was friends heck word mice cat` | 0.7061 | 0 | `friend heck word mouse cat` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 69 | mic | `dang bad and dog think is day` | 0.5186 | 2 | `dang bad dog think day` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 70 | file | `movie was happy this` | -0.747 | 1 | `movie happy` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 71 | mic | `today and this today` | 0.0654 | 2 | `today today` | Positive | Positive | Negative | Negative | PASS |
| 72 | file | `friend cat happy movie not` | 0.7308 | 0 | `friend cat happy movie` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 73 | mic | `cat` | -0.6269 | 2 | `cat` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 74 | mic | `friend` | -0.0205 | 2 | `friend` | Negative | Negative | Positive | Positive | PASS |
| 75 | mic | `today friends today so love are hello` | -0.816 | 2 | `today friend today love hello` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 76 | mic | `word think really so cats` | 0.6877 | 1 | `word think really cat` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 77 | file | `day dogs heck` | -0.6011 | 0 | `day dog heck` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 78 | file | `the is mice dog friend dang a` | 0.0717 | 2 | `mouse dog friend dang` | Positive | Positive | Negative | Negative | PASS |
| 79 | mic | `words I` | -0.6091 | 0 | `word` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 80 | file | `the think this today` | 0.2822 | 1 | `think today` | Positive | Positive | Negative | Negative | PASS |
| 81 | file | `movie words was happy bad today this dogs` | -0.981 | 2 | `movie word happy bad today dog` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 82 | file | `heck` | 0.2661 | 2 | `heck` | Positive | Positive | Negative | Negative | PASS |
| 83 | mic | `words not very very bad movie movies love` | -0.8423 | 0 | `word bad movie movie love` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 84 | mic | `that bad feet darn that is to are` | 0.0553 | 0 | `bad foot darn` | Positive | Positive | Negative | Negative | PASS |
| 85 | mic | `good really not days think love great` | -0.9468 | 1 | `good really day think love great` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 86 | file | `are day friends is day` | 0.4345 | 1 | `day friend day` | Positive | Positive | Negative | Negative | PASS |
| 87 | file | `day and cat a cats sad it are` | -0.1623 | 0 | `day cat cat sad` | Negative | Negative | Positive | Positive | PASS |
| 88 | mic | `feet love very is` | -0.0021 | 2 | `foot love` | Negative | Negative | Positive | Positive | PASS |
| 89 | mic | `it think words and very really very` | -0.3722 | 0 | `think word really` | Negative | Negative | Positive | Positive | PASS |
| 90 | mic | `is i sad` | 0.1731 | 1 | `sad` | Positive | Positive | Negative | Negative | PASS |
| 91 | file | `cats hate days really` | 0.9529 | 0 | `cat hate day really` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 92 | mic | `dog` | -0.4893 | 2 | `dog` | Negative | Negative | Positive | Positive | PASS |
| 93 | file | `is so dang love cats darn` | 0.334 | 0 | `dang love cat darn` | Positive | Positive | Negative | Negative | PASS |
| 94 | mic | `movie dog` | -0.6633 | 1 | `movie dog` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 95 | mic | `not really` | 0.8496 | 0 | `really` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 96 | mic | `not i is good` | 0.0833 | 1 | `good` | Positive | Positive | Negative | Negative | PASS |
| 97 | mic | `a I` | -0.2283 | 0 | `` | Negative | Negative | Positive | Positive | PASS |
| 98 | mic | `i movie darn darn really is` | 0.1183 | 0 | `movie darn darn really` | Positive | Positive | Negative | Negative | PASS |
| 99 | file | `that very day` | 0.4957 | 0 | `day` | Positive | Positive | Negative | Negative | PASS |
| 100 | file | `cat was this sad happy hello` | 0.3734 | 1 | `cat sad happy hello` | Positive | Positive | Negative | Negative | PASS |
| 101 | file | `so words good I it think` | 0.2585 | 1 | `word good think` | Positive | Positive | Negative | Negative | PASS |
| 102 | mic | `and I that I that` | 0.7553 | 0 | `` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 103 | file | `cat is it bad day heck` | 0.9449 | 2 | `cat bad day heck` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 104 | file | `sad great happy hello to very friend today` | 0.909 | 0 | `sad great happy hello friend today` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 105 | file | `today feet dang dang hello` | -0.1114 | 0 | `today foot dang dang hello` | Negative | Negative | Positive | Positive | PASS |
| 106 | file | `a great feet movie a a` | -0.5452 | 2 | `great foot movie` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 107 | mic | `movies friends really bad to this think dog` | 0.2441 | 2 | `movie friend really bad think dog` | Positive | Positive | Negative | Negative | PASS |
| 108 | mic | `dogs heck friends really bad dogs feet` | 0.9574 | 2 | `dog heck friend really bad dog foot` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 109 | file | `to this friend not` | 0.073 | 1 | `friend` | Positive | Positive | Negative | Negative | PASS |
| 110 | mic | `day cat so friend love to cats friend` | 0.7313 | 2 | `day cat friend love cat friend` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 111 | file | `feet dang was I hate to friend love` | 0.1609 | 1 | `foot dang hate friend love` | Positive | Positive | Negative | Negative | PASS |
| 112 | file | `heck to so words words` | -0.5483 | 0 | `heck word word` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 113 | file | `feet to mice day this it feet` | -0.1574 | 0 | `foot mouse day foot` | Negative | Negative | Positive | Positive | PASS |
| 114 | file | `cat was to i` | -0.786 | 1 | `cat` | Very Negative | Very Negative | Very Positive | Very Positive | PASS |
| 115 | file | `think not good bad sad dog` | 0.0261 | 2 | `think good bad sad dog` | Positive | Positive | Negative | Negative | PASS |
| 116 | file | `my day` | -0.306 | 0 | `day` | Negative | Negative | Positive | Positive | PASS |
| 117 | mic | `heck today is dang my bad` | 0.781 | 2 | `heck today dang bad` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 118 | mic | `and cat sad good words day` | 0.7197 | 0 | `cat sad good word day` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 119 | file | `happy good think I is the great` | 0.8363 | 1 | `happy good think great` | Very Positive | Very Positive | Very Negative | Very Negative | PASS |
| 120 | mic | `hate my` | -0.0489 | 0 | `hate` | Negative | Negative | Positive | Positive | PASS |

**Smallest failing example on ProfanityChecker.py:** none: the invariant held on every case

## The invariant broken on purpose (in a temporary copy)

| break | code changed | to | failing cases | smallest failing example | first broken part |
|---|---|---|---|---|---|
| edge 0.5 moved into Very Positive | `if sentiment_scores['compound'] > 0.5:` | `if sentiment_scores['compound'] >= 0.5:` | 2 of 120 | `{'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 0.5, 'pos': 0.5, 'compound': 0.5}, 'prior_runs': 0}` | the label is the band of the compound score |
| 0 moved into Positive | `elif sentiment_scores['compound'] > 0:` | `elif sentiment_scores['compound'] >= 0:` | 1 of 120 | `{'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}` | the label is the band of the compound score |
| Very Negative labelled Negative | `sentiment_label = 'Very Negative'` | `sentiment_label = 'Negative'` | 59 of 120 | `{'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 0.5, 'pos': 0.5, 'compound': 1.0}, 'prior_runs': 0}` | -c gets the mirror label |
| CSV overwritten instead of appended | `with open('profanitycheckeroutput.csv', 'a', newline='') as file:` | `with open('profanitycheckeroutput.csv', 'w', newline='') as file:` | 76 of 120 | `{'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 1}` | the run matches the reference (prints, calls, CSV rows, files) |

## Expected vs actual

| check | input | expected | actual | result |
|---|---|---|---|---|
| break 'edge 0.5 moved into Very Positive': code found once | `if sentiment_scores['compound'] > 0.5:` | `1` | `1` | PASS |
| break 'edge 0.5 moved into Very Positive': caught | `if sentiment_scores['compound'] >= 0.5:` | `True` | `True` | PASS |
| break 'edge 0.5 moved into Very Positive': smallest failing example | `if sentiment_scores['compound'] >= 0.5:` | `({'mode': 'mic', 'text': 'hello', 'prior_runs': 0, 'scores': {'neg': 0.0, 'neu': 0.5, 'pos': 0.5, 'compound': 0.5}}, 'the label is the band of the compound score')` | `({'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 0.5, 'pos': 0.5, 'compound': 0.5}, 'prior_runs': 0}, 'the label is the band of the compound score')` | PASS |
| break '0 moved into Positive': code found once | `elif sentiment_scores['compound'] > 0:` | `1` | `1` | PASS |
| break '0 moved into Positive': caught | `elif sentiment_scores['compound'] >= 0:` | `True` | `True` | PASS |
| break '0 moved into Positive': smallest failing example | `elif sentiment_scores['compound'] >= 0:` | `({'mode': 'mic', 'text': 'hello', 'prior_runs': 0, 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}}, 'the label is the band of the compound score')` | `({'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}, 'the label is the band of the compound score')` | PASS |
| break 'Very Negative labelled Negative': code found once | `sentiment_label = 'Very Negative'` | `1` | `1` | PASS |
| break 'Very Negative labelled Negative': caught | `sentiment_label = 'Negative'` | `True` | `True` | PASS |
| break 'Very Negative labelled Negative': smallest failing example | `sentiment_label = 'Negative'` | `({'mode': 'mic', 'text': 'hello', 'prior_runs': 0, 'scores': {'neg': 0.0, 'neu': 0.5, 'pos': 0.5, 'compound': 1.0}}, '-c gets the mirror label')` | `({'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 0.5, 'pos': 0.5, 'compound': 1.0}, 'prior_runs': 0}, '-c gets the mirror label')` | PASS |
| break 'CSV overwritten instead of appended': code found once | `with open('profanitycheckeroutput.csv', 'a', newline='') as file:` | `1` | `1` | PASS |
| break 'CSV overwritten instead of appended': caught | `with open('profanitycheckeroutput.csv', 'w', newline='') as file:` | `True` | `True` | PASS |
| break 'CSV overwritten instead of appended': smallest failing example | `with open('profanitycheckeroutput.csv', 'w', newline='') as file:` | `({'mode': 'mic', 'text': 'hello', 'prior_runs': 1, 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}}, 'the run matches the reference (prints, calls, CSV rows, files)')` | `({'mode': 'mic', 'text': 'hello', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 1}, 'the run matches the reference (prints, calls, CSV rows, files)')` | PASS |
| the real script is unchanged by the tests | `/home/user/python-scripts/Profanity Checker/ProfanityChecker.py` | `'import speech_recognition as sr\nimport requests\nimport nltk\nimport csv\nfrom nltk.tokenize import word_tokenize\nfrom nltk.corpus import stopwords\nfrom nltk.stem import WordNetLemmatizer\nfrom vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer\nimport tkinter as tk\nfrom tkinter import filedialog\n\nnltk.download(\'wordnet\')\n\nnltk.download(\'punkt\')\nnltk.download(\'stopwords\')\n\n# Initialize the recognizer\nr = sr.Recognizer()\n\n# Ask the user whether to record from the microphone or select a file\nroot = tk.Tk()\nroot.withdraw()\nmode = input("Enter \'mic\' to record from microphone or \'file\' to select a file: ")\n\nif mode == \'mic\':\n    # Record audio from the user\n    with sr.Microphone() as source:\n        print("Say something!")\n        audio = r.listen(source)\n\n    # Use Google Speech Recognition to convert audio to text\n    try:\n        text = r.recognize_google(audio)\n        print("You said: " + text)\n\n    except sr.UnknownValueError:\n        print("Google Speech Recognition could not understand audio")\n    except sr.RequestError as e:\n        print("Could not request results from Google Speech Recognition service; {0}".format(e))\n\nelif mode == \'file\':\n    # Select a file using a dialog box\n    file_path = filedialog.askopenfilename()\n    print("Selected file:", file_path)\n\n    # Convert audio file to audio data\n    with sr.AudioFile(file_path) as source:\n        audio = r.record(source)\n\n    # Use Google Speech Recognition to convert audio to text\n    try:\n        text = r.recognize_google(audio)\n        print("Transcription: " + text)\n        \n\n    except sr.UnknownValueError:\n        print("Google Speech Recognition could not understand audio")\n    except sr.RequestError as e:\n        print("Could not request results from Google Speech Recognition service; {0}".format(e))\n\nelse:\n    print("Invalid mode selected.")\n\n    # Preprocess the text\nstop_words = set(stopwords.words(\'english\'))\nlemmatizer = WordNetLemmatizer()\ntokens = word_tokenize(text)\nfiltered_tokens = [lemmatizer.lemmatize(w.lower()) for w in tokens if not w.lower() in stop_words]\nfiltered_text = \' \'.join(filtered_tokens)\n\n# Check for profanity in the text using the API\nresponse = requests.get("https://www.purgomalum.com/service/json?text=" + filtered_text)\nresult = response.json()\n\nif result[\'result\'] == filtered_text:\n    print("No profanity detected!")\nelse:\n    print("Profanity detected!")\n    print("Censored text: " + result[\'result\'])\n\n# Analyze sentiment of the text using VADER\nanalyzer = SentimentIntensityAnalyzer()\nsentiment_scores = analyzer.polarity_scores(text)\n\n# Print sentiment scores\nprint("\\nSentiment Scores:")\nfor key, value in sentiment_scores.items():\n    print(key, \': \', value)\n\n# Invariant (tested by ProfanityInvariantTest.py; run: python3 work/R35-T004/check.py):\n# the label depends only on the compound score c (-1 to 1) and follows five ordered bands:\n#   Very Negative: c < -0.5  \|  Negative: -0.5 <= c < 0  \|  Neutral: c == 0\n#   Positive: 0 < c <= 0.5   \|  Very Positive: c > 0.5\n# So a higher score never gets a lower label, and -c always gets the mirror label of c\n# (Very Positive <-> Very Negative, Positive <-> Negative, Neutral stays Neutral).\n# Example: "I think the cats are darn happy today" scores c = 0.5719, so its label is\n# "Very Positive"; a score of -0.5719 would get "Very Negative".\n# Print sentiment label based on compound score\nsentiment_label = \'\'\nif sentiment_scores[\'compound\'] > 0.5:\n    sentiment_label = \'Very Positive\'\nelif sentiment_scores[\'compound\'] > 0:\n    sentiment_label = \'Positive\'\nelif sentiment_scores[\'compound\'] == 0:\n    sentiment_label = \'Neutral\'\nelif sentiment_scores[\'compound\'] < -0.5:\n    sentiment_label = \'Very Negative\'\nelse:\n    sentiment_label = \'Negative\'\n\nprint("\\nSentiment Label: " + sentiment_label)\n\n# Write input and output to CSV file\n# Each run appends (never overwrites) two rows: the header row, then this run\'s data row\n# with the same text, scores and label that were printed above.\nwith open(\'profanitycheckeroutput.csv\', \'a\', newline=\'\') as file:\n    writer = csv.writer(file)\n    #name the columns\n    writer.writerow([\'Input Text\', \'Filtered Text\', \'Positive Score\', \'Negative Score\', \'Neutral Score\', \'Compound Score\', \'Sentiment Label\'])\n    #write the data\n\n    \n    writer.writerow([text, filtered_text, sentiment_scores[\'pos\'], sentiment_scores[\'neg\'], sentiment_scores[\'neu\'], sentiment_scores[\'compound\'], sentiment_label])\n\n'` | `'import speech_recognition as sr\nimport requests\nimport nltk\nimport csv\nfrom nltk.tokenize import word_tokenize\nfrom nltk.corpus import stopwords\nfrom nltk.stem import WordNetLemmatizer\nfrom vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer\nimport tkinter as tk\nfrom tkinter import filedialog\n\nnltk.download(\'wordnet\')\n\nnltk.download(\'punkt\')\nnltk.download(\'stopwords\')\n\n# Initialize the recognizer\nr = sr.Recognizer()\n\n# Ask the user whether to record from the microphone or select a file\nroot = tk.Tk()\nroot.withdraw()\nmode = input("Enter \'mic\' to record from microphone or \'file\' to select a file: ")\n\nif mode == \'mic\':\n    # Record audio from the user\n    with sr.Microphone() as source:\n        print("Say something!")\n        audio = r.listen(source)\n\n    # Use Google Speech Recognition to convert audio to text\n    try:\n        text = r.recognize_google(audio)\n        print("You said: " + text)\n\n    except sr.UnknownValueError:\n        print("Google Speech Recognition could not understand audio")\n    except sr.RequestError as e:\n        print("Could not request results from Google Speech Recognition service; {0}".format(e))\n\nelif mode == \'file\':\n    # Select a file using a dialog box\n    file_path = filedialog.askopenfilename()\n    print("Selected file:", file_path)\n\n    # Convert audio file to audio data\n    with sr.AudioFile(file_path) as source:\n        audio = r.record(source)\n\n    # Use Google Speech Recognition to convert audio to text\n    try:\n        text = r.recognize_google(audio)\n        print("Transcription: " + text)\n        \n\n    except sr.UnknownValueError:\n        print("Google Speech Recognition could not understand audio")\n    except sr.RequestError as e:\n        print("Could not request results from Google Speech Recognition service; {0}".format(e))\n\nelse:\n    print("Invalid mode selected.")\n\n    # Preprocess the text\nstop_words = set(stopwords.words(\'english\'))\nlemmatizer = WordNetLemmatizer()\ntokens = word_tokenize(text)\nfiltered_tokens = [lemmatizer.lemmatize(w.lower()) for w in tokens if not w.lower() in stop_words]\nfiltered_text = \' \'.join(filtered_tokens)\n\n# Check for profanity in the text using the API\nresponse = requests.get("https://www.purgomalum.com/service/json?text=" + filtered_text)\nresult = response.json()\n\nif result[\'result\'] == filtered_text:\n    print("No profanity detected!")\nelse:\n    print("Profanity detected!")\n    print("Censored text: " + result[\'result\'])\n\n# Analyze sentiment of the text using VADER\nanalyzer = SentimentIntensityAnalyzer()\nsentiment_scores = analyzer.polarity_scores(text)\n\n# Print sentiment scores\nprint("\\nSentiment Scores:")\nfor key, value in sentiment_scores.items():\n    print(key, \': \', value)\n\n# Invariant (tested by ProfanityInvariantTest.py; run: python3 work/R35-T004/check.py):\n# the label depends only on the compound score c (-1 to 1) and follows five ordered bands:\n#   Very Negative: c < -0.5  \|  Negative: -0.5 <= c < 0  \|  Neutral: c == 0\n#   Positive: 0 < c <= 0.5   \|  Very Positive: c > 0.5\n# So a higher score never gets a lower label, and -c always gets the mirror label of c\n# (Very Positive <-> Very Negative, Positive <-> Negative, Neutral stays Neutral).\n# Example: "I think the cats are darn happy today" scores c = 0.5719, so its label is\n# "Very Positive"; a score of -0.5719 would get "Very Negative".\n# Print sentiment label based on compound score\nsentiment_label = \'\'\nif sentiment_scores[\'compound\'] > 0.5:\n    sentiment_label = \'Very Positive\'\nelif sentiment_scores[\'compound\'] > 0:\n    sentiment_label = \'Positive\'\nelif sentiment_scores[\'compound\'] == 0:\n    sentiment_label = \'Neutral\'\nelif sentiment_scores[\'compound\'] < -0.5:\n    sentiment_label = \'Very Negative\'\nelse:\n    sentiment_label = \'Negative\'\n\nprint("\\nSentiment Label: " + sentiment_label)\n\n# Write input and output to CSV file\n# Each run appends (never overwrites) two rows: the header row, then this run\'s data row\n# with the same text, scores and label that were printed above.\nwith open(\'profanitycheckeroutput.csv\', \'a\', newline=\'\') as file:\n    writer = csv.writer(file)\n    #name the columns\n    writer.writerow([\'Input Text\', \'Filtered Text\', \'Positive Score\', \'Negative Score\', \'Neutral Score\', \'Compound Score\', \'Sentiment Label\'])\n    #write the data\n\n    \n    writer.writerow([text, filtered_text, sentiment_scores[\'pos\'], sentiment_scores[\'neg\'], sentiment_scores[\'neu\'], sentiment_scores[\'compound\'], sentiment_label])\n\n'` | PASS |
| band table at the edges | `[-1.0, -0.5001, -0.5, -0.0001, 0.0, 0.0001, 0.5, 0.5001, 1.0]` | `['Very Negative', 'Very Negative', 'Negative', 'Negative', 'Neutral', 'Positive', 'Positive', 'Very Positive', 'Very Positive']` | `['Very Negative', 'Very Negative', 'Negative', 'Negative', 'Neutral', 'Positive', 'Positive', 'Very Positive', 'Very Positive']` | PASS |
| ordinary input: outcome | `{'mode': 'file', 'text': 'I think the cats are darn happy today', 'scores': {'neg': 0.0, 'neu': 0.654, 'pos': 0.346, 'compound': 0.5719}, 'prior_runs': 1}` | `finished` | `finished` | PASS |
| ordinary input: printed | `{'mode': 'file', 'text': 'I think the cats are darn happy today', 'scores': {'neg': 0.0, 'neu': 0.654, 'pos': 0.346, 'compound': 0.5719}, 'prior_runs': 1}` | `['Selected file: clip.wav', 'Transcription: I think the cats are darn happy today', 'Profanity detected!', 'Censored text: think cat **** happy today', '', 'Sentiment Scores:', 'neg :  0.0', 'neu :  0.654', 'pos :  0.346', 'compound :  0.5719', '', 'Sentiment Label: Very Positive']` | `['Selected file: clip.wav', 'Transcription: I think the cats are darn happy today', 'Profanity detected!', 'Censored text: think cat **** happy today', '', 'Sentiment Scores:', 'neg :  0.0', 'neu :  0.654', 'pos :  0.346', 'compound :  0.5719', '', 'Sentiment Label: Very Positive']` | PASS |
| ordinary input: calls | `{'mode': 'file', 'text': 'I think the cats are darn happy today', 'scores': {'neg': 0.0, 'neu': 0.654, 'pos': 0.346, 'compound': 0.5719}, 'prior_runs': 1}` | `[('nltk.download', 'wordnet'), ('nltk.download', 'punkt'), ('nltk.download', 'stopwords'), ('tkinter.Tk',), ('Tk.withdraw',), ('input', "Enter 'mic' to record from microphone or 'file' to select a file: "), ('filedialog.askopenfilename',), ('record', 'clip.wav'), ('recognize_google',), ('requests.get', 'https://www.purgomalum.com/service/json?text=think cat darn happy today'), ('polarity_scores', 'I think the cats are darn happy today')]` | `[('nltk.download', 'wordnet'), ('nltk.download', 'punkt'), ('nltk.download', 'stopwords'), ('tkinter.Tk',), ('Tk.withdraw',), ('input', "Enter 'mic' to record from microphone or 'file' to select a file: "), ('filedialog.askopenfilename',), ('record', 'clip.wav'), ('recognize_google',), ('requests.get', 'https://www.purgomalum.com/service/json?text=think cat darn happy today'), ('polarity_scores', 'I think the cats are darn happy today')]` | PASS |
| ordinary input: csv rows | `{'mode': 'file', 'text': 'I think the cats are darn happy today', 'scores': {'neg': 0.0, 'neu': 0.654, 'pos': 0.346, 'compound': 0.5719}, 'prior_runs': 1}` | `[['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'], ['earlier run 1', 'earlier run 1', '0.0', '0.0', '1.0', '0.0', 'Neutral'], ['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'], ['I think the cats are darn happy today', 'think cat darn happy today', '0.346', '0.0', '0.654', '0.5719', 'Very Positive']]` | `[['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'], ['earlier run 1', 'earlier run 1', '0.0', '0.0', '1.0', '0.0', 'Neutral'], ['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'], ['I think the cats are darn happy today', 'think cat darn happy today', '0.346', '0.0', '0.654', '0.5719', 'Very Positive']]` | PASS |
| ordinary input: files | `{'mode': 'file', 'text': 'I think the cats are darn happy today', 'scores': {'neg': 0.0, 'neu': 0.654, 'pos': 0.346, 'compound': 0.5719}, 'prior_runs': 1}` | `['profanitycheckeroutput.csv']` | `['profanitycheckeroutput.csv']` | PASS |
| ordinary input: inputs unchanged | `{'mode': 'file', 'text': 'I think the cats are darn happy today', 'scores': {'neg': 0.0, 'neu': 0.654, 'pos': 0.346, 'compound': 0.5719}, 'prior_runs': 1}` | `True` | `True` | PASS |
| smallest input: outcome | `{'mode': 'mic', 'text': 'hi', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}` | `finished` | `finished` | PASS |
| smallest input: printed | `{'mode': 'mic', 'text': 'hi', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}` | `['Say something!', 'You said: hi', 'No profanity detected!', '', 'Sentiment Scores:', 'neg :  0.0', 'neu :  1.0', 'pos :  0.0', 'compound :  0.0', '', 'Sentiment Label: Neutral']` | `['Say something!', 'You said: hi', 'No profanity detected!', '', 'Sentiment Scores:', 'neg :  0.0', 'neu :  1.0', 'pos :  0.0', 'compound :  0.0', '', 'Sentiment Label: Neutral']` | PASS |
| smallest input: calls | `{'mode': 'mic', 'text': 'hi', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}` | `[('nltk.download', 'wordnet'), ('nltk.download', 'punkt'), ('nltk.download', 'stopwords'), ('tkinter.Tk',), ('Tk.withdraw',), ('input', "Enter 'mic' to record from microphone or 'file' to select a file: "), ('listen', 'microphone'), ('recognize_google',), ('requests.get', 'https://www.purgomalum.com/service/json?text=hi'), ('polarity_scores', 'hi')]` | `[('nltk.download', 'wordnet'), ('nltk.download', 'punkt'), ('nltk.download', 'stopwords'), ('tkinter.Tk',), ('Tk.withdraw',), ('input', "Enter 'mic' to record from microphone or 'file' to select a file: "), ('listen', 'microphone'), ('recognize_google',), ('requests.get', 'https://www.purgomalum.com/service/json?text=hi'), ('polarity_scores', 'hi')]` | PASS |
| smallest input: csv rows | `{'mode': 'mic', 'text': 'hi', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}` | `[['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'], ['hi', 'hi', '0.0', '0.0', '1.0', '0.0', 'Neutral']]` | `[['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'], ['hi', 'hi', '0.0', '0.0', '1.0', '0.0', 'Neutral']]` | PASS |
| smallest input: files | `{'mode': 'mic', 'text': 'hi', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}` | `['profanitycheckeroutput.csv']` | `['profanitycheckeroutput.csv']` | PASS |
| smallest input: inputs unchanged | `{'mode': 'mic', 'text': 'hi', 'scores': {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}, 'prior_runs': 0}` | `True` | `True` | PASS |
| generator: number of cases | `SEED=2026` | `120` | `120` | PASS |
| generator: the same seed gives the same cases | `SEED=2026` | `True` | `True` | PASS |
| generator: first case is the readable small case | `case 1` | `{'mode': 'mic', 'text': 'hello my friends', 'scores': {'neg': 0.0, 'neu': 0.392, 'pos': 0.608, 'compound': 0.4767}, 'prior_runs': 0}` | `{'mode': 'mic', 'text': 'hello my friends', 'scores': {'neg': 0.0, 'neu': 0.392, 'pos': 0.608, 'compound': 0.4767}, 'prior_runs': 0}` | PASS |
| generator: cases outside the input domain | `all cases` | `[]` | `[]` | PASS |
| generator: every edge score is used | `[-1.0, -0.5001, -0.5, -0.4999, -0.0001, 0.0, 0.0001, 0.4999, 0.5, 0.5001, 1.0]` | `True` | `True` | PASS |
| coverage: labels | `all cases` | `['Negative', 'Neutral', 'Positive', 'Very Negative', 'Very Positive']` | `['Negative', 'Neutral', 'Positive', 'Very Negative', 'Very Positive']` | PASS |
| coverage: modes | `all cases` | `['mic', 'file']` | `['mic', 'file']` | PASS |
| coverage: earlier CSV runs | `all cases` | `[0, 1, 2]` | `[0, 1, 2]` | PASS |
| coverage: cases with and without profanity | `all cases` | `[True, True]` | `[True, True]` | PASS |
| coverage: a transcript made only of stop words | `all cases` | `True` | `True` | PASS |
| precondition: NLTK data is downloaded first (faked: no network) | `nltk.download('wordnet')` | `1` | `1` | PASS |
| precondition: NLTK data is downloaded first (faked: no network) - punkt | `nltk.download('punkt')` | `1` | `1` | PASS |
| precondition: NLTK data is downloaded first (faked: no network) - stopwords | `nltk.download('stopwords')` | `1` | `1` | PASS |
| precondition: a hidden tkinter window is created (faked: no screen) | `root = tk.Tk()` | `1` | `1` | PASS |
| precondition: a hidden tkinter window is created (faked: no screen) - withdraw | `root.withdraw()` | `1` | `1` | PASS |
| precondition: the mode is typed by the user (faked input) | `mode = input("Enter 'mic' to record from microphone or 'file' to select a file: ")` | `1` | `1` | PASS |
| precondition: 'mic' records from the microphone | `if mode == 'mic':` | `1` | `1` | PASS |
| precondition: 'mic' records from the microphone - listen | `audio = r.listen(source)` | `1` | `1` | PASS |
| precondition: 'file' asks for a file in a dialog and records it | `file_path = filedialog.askopenfilename()` | `1` | `1` | PASS |
| precondition: 'file' asks for a file in a dialog and records it - record | `audio = r.record(source)` | `1` | `1` | PASS |
| precondition: the transcript comes from Google Speech Recognition (faked) | `text = r.recognize_google(audio)` | `2` | `2` | PASS |
| precondition: stop words are NLTK's English list | `stop_words = set(stopwords.words('english'))` | `1` | `1` | PASS |
| precondition: the transcript is split into tokens | `tokens = word_tokenize(text)` | `1` | `1` | PASS |
| precondition: tokens are lowercased, stop words dropped, the rest lemmatized, order kept | `filtered_tokens = [lemmatizer.lemmatize(w.lower()) for w in tokens if not w.lower() in stop_words]` | `1` | `1` | PASS |
| precondition: the filtered text is the tokens joined by single spaces | `filtered_text = ' '.join(filtered_tokens)` | `1` | `1` | PASS |
| precondition: the filtered text is sent to purgomalum.com (faked service) | `response = requests.get("https://www.purgomalum.com/service/json?text=" + filtered_text)` | `1` | `1` | PASS |
| precondition: profanity is reported when the service changed the filtered text | `if result['result'] == filtered_text:` | `1` | `1` | PASS |
| precondition: sentiment is scored on the original transcript (faked VADER) | `sentiment_scores = analyzer.polarity_scores(text)` | `1` | `1` | PASS |
| precondition: scores are printed in the analyzer's key order | `for key, value in sentiment_scores.items():` | `1` | `1` | PASS |
| precondition: band: c > 0.5 is Very Positive | `if sentiment_scores['compound'] > 0.5:` | `1` | `1` | PASS |
| precondition: band: 0 < c <= 0.5 is Positive | `elif sentiment_scores['compound'] > 0:` | `1` | `1` | PASS |
| precondition: band: c == 0 is Neutral | `elif sentiment_scores['compound'] == 0:` | `1` | `1` | PASS |
| precondition: band: c < -0.5 is Very Negative | `elif sentiment_scores['compound'] < -0.5:` | `1` | `1` | PASS |
| precondition: band: anything else (-0.5 <= c < 0) is Negative | `sentiment_label = 'Negative'` | `1` | `1` | PASS |
| precondition: the CSV is opened for appending, in the current folder | `with open('profanitycheckeroutput.csv', 'a', newline='') as file:` | `1` | `1` | PASS |
| precondition: every run writes the header row | `writer.writerow(['Input Text', 'Filtered Text', 'Positive Score', 'Negative Score', 'Neutral Score', 'Compound Score', 'Sentiment Label'])` | `1` | `1` | PASS |
| precondition: then the data row, in this column order | `writer.writerow([text, filtered_text, sentiment_scores['pos'], sentiment_scores['neg'], sentiment_scores['neu'], sentiment_scores['compound'], sentiment_label])` | `1` | `1` | PASS |
| property: labels never go down as the score goes up | `120 cases, SEED=2026` | `True` | `True` | PASS |
| property: smallest failing example | `120 cases, SEED=2026` | `None` | `None` | PASS |
| property: cases breaking the invariant | `120 cases, SEED=2026` | `0` | `0` | PASS |

## unittest output

```
test_each_deliberate_break_is_caught_with_its_smallest_example (ProfanityInvariantTest.BrokenInvariantTests.test_each_deliberate_break_is_caught_with_its_smallest_example) ... ok
test_bands_table_at_the_edges (ProfanityInvariantTest.FixtureTests.test_bands_table_at_the_edges) ... ok
test_ordinary_input (ProfanityInvariantTest.FixtureTests.test_ordinary_input) ... ok
test_smallest_input (ProfanityInvariantTest.FixtureTests.test_smallest_input) ... ok
test_generator (ProfanityInvariantTest.GeneratorTests.test_generator) ... ok
test_each_precondition_is_set_up_by_its_source_lines (ProfanityInvariantTest.PreconditionTests.test_each_precondition_is_set_up_by_its_source_lines) ... ok
test_invariant_holds_on_every_seeded_case (ProfanityInvariantTest.PropertyTests.test_invariant_holds_on_every_seeded_case) ... ok

----------------------------------------------------------------------
Ran 7 tests in 3.019s

OK
```
