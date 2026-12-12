# R35-T001 evidence: Web Scraper contract regression tests

- Run: final, after the contract docstring was added
- Command: `python3 work/R35-T001/check.py`
- Date (UTC): 2026-12-12 11:02:37
- Tests run: 10, passed: 10, failures: 0, errors: 0 -> **PASS**

## Tool versions

| tool | version |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39 |
| requests | 2.34.2 |
| beautifulsoup4 | 4.15.0 |

## Preconditions and the source line that sets each one up

| precondition | source line | code |
|---|---|---|
| the page address is fixed | Web_Scraper.py:L18 | `URL = "https://www.python.org/blogs/"` |
| exactly one GET request is made, to URL | Web_Scraper.py:L21 | `response = requests.get(URL)` |
| only response.content is read, parsed with html.parser | Web_Scraper.py:L24 | `soup = BeautifulSoup(response.content, "html.parser")` |
| titles are the <h2> tags with class blog-title | Web_Scraper.py:L27 | `titles = soup.find_all('h2', class_='blog-title')` |
| printed titles are numbered from 1 and stripped | Web_Scraper.py:L32 | `print(f"{i}. {title.get_text(strip=True)}")` |
| blog_titles.txt is opened in write mode, in the current folder | Web_Scraper.py:L35 | `with open("blog_titles.txt", "w") as file:` |
| each saved line is the stripped title plus a newline | Web_Scraper.py:L37 | `file.write(title.get_text(strip=True) + "\n")` |

## Inputs (fixtures)

- **smallest**: `b'<html></html>'`
- **ordinary**: `b'<html><body>\n<h2 class="blog-title">  Python 3.14 released  </h2>\n<h2 class="blog-title"><a href="/pycon">Welcome to PyCon</a></h2>\n<h2 class="sidebar">Not a blog title</h2>\n<h3 class="blog-title">Wrong tag</h3>\n</body></html>'`
- **repeated**: `b'<html><body>\n<h2 class="blog-title">Same title</h2>\n<h2 class="blog-title">Same title</h2>\n</body></html>'`
- network: `requests.get` is patched to return the fixture above
- files: the script runs in a fresh temporary folder

## Expected vs actual

| check | expected | actual | result |
|---|---|---|---|
| blog_titles.txt already holds 'OLD TITLE' | `'Python 3.14 released\nWelcome to PyCon\n'` | `'Python 3.14 released\nWelcome to PyCon\n'` | PASS |
| files in the working folder after a run | `['blog_titles.txt']` | `['blog_titles.txt']` | PASS |
| blog_titles.txt, ordinary input | `'Python 3.14 released\nWelcome to PyCon\n'` | `'Python 3.14 released\nWelcome to PyCon\n'` | PASS |
| blog_titles.txt, repeated title | `'Same title\nSame title\n'` | `'Same title\nSame title\n'` | PASS |
| blog_titles.txt, smallest input | `` | `` | PASS |
| requests.get calls | `[call('https://www.python.org/blogs/')]` | `[call('https://www.python.org/blogs/')]` | PASS |
| precondition: the page address is fixed (Web_Scraper.py:L18), lines found | `1` | `1` | PASS |
| precondition: exactly one GET request is made, to URL (Web_Scraper.py:L21), lines found | `1` | `1` | PASS |
| precondition: only response.content is read, parsed with html.parser (Web_Scraper.py:L24), lines found | `1` | `1` | PASS |
| precondition: titles are the <h2> tags with class blog-title (Web_Scraper.py:L27), lines found | `1` | `1` | PASS |
| precondition: printed titles are numbered from 1 and stripped (Web_Scraper.py:L32), lines found | `1` | `1` | PASS |
| precondition: blog_titles.txt is opened in write mode, in the current folder (Web_Scraper.py:L35), lines found | `1` | `1` | PASS |
| precondition: each saved line is the stripped title plus a newline (Web_Scraper.py:L37), lines found | `1` | `1` | PASS |
| printed output, ordinary input | `"Python.org Blog Titles:\n\n1. Python 3.14 released\n2. Welcome to PyCon\n\nBlog titles saved to 'blog_titles.txt'.\n"` | `"Python.org Blog Titles:\n\n1. Python 3.14 released\n2. Welcome to PyCon\n\nBlog titles saved to 'blog_titles.txt'.\n"` | PASS |
| printed output, repeated title | `"Python.org Blog Titles:\n\n1. Same title\n2. Same title\n\nBlog titles saved to 'blog_titles.txt'.\n"` | `"Python.org Blog Titles:\n\n1. Same title\n2. Same title\n\nBlog titles saved to 'blog_titles.txt'.\n"` | PASS |
| printed output, smallest input | `"Python.org Blog Titles:\n\n\nBlog titles saved to 'blog_titles.txt'.\n"` | `"Python.org Blog Titles:\n\n\nBlog titles saved to 'blog_titles.txt'.\n"` | PASS |

## unittest output

```
test_existing_file_is_overwritten_not_appended (WebScraperTest.FileMutationTests.test_existing_file_is_overwritten_not_appended) ... ok
test_no_other_file_is_created (WebScraperTest.FileMutationTests.test_no_other_file_is_created) ... ok
test_ordinary_input_writes_one_title_per_line (WebScraperTest.FileMutationTests.test_ordinary_input_writes_one_title_per_line) ... ok
test_repeated_titles_are_all_saved (WebScraperTest.FileMutationTests.test_repeated_titles_are_all_saved) ... ok
test_smallest_input_writes_an_empty_file (WebScraperTest.FileMutationTests.test_smallest_input_writes_an_empty_file) ... ok
test_one_get_request_to_the_fixed_url (WebScraperTest.NetworkTests.test_one_get_request_to_the_fixed_url) ... ok
test_each_precondition_is_set_up_by_one_source_line (WebScraperTest.PreconditionTests.test_each_precondition_is_set_up_by_one_source_line) ... ok
test_ordinary_input_prints_numbered_stripped_titles (WebScraperTest.PrintedResultTests.test_ordinary_input_prints_numbered_stripped_titles) ... ok
test_repeated_titles_are_all_printed (WebScraperTest.PrintedResultTests.test_repeated_titles_are_all_printed) ... ok
test_smallest_input_prints_only_header_and_footer (WebScraperTest.PrintedResultTests.test_smallest_input_prints_only_header_and_footer) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.013s

OK
```
