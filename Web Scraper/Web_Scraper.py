"""Web Scraper: print and save the blog titles listed on python.org/blogs.

Contract (locked by WebScraperTest.py, run by work/R35-T001/check.py):
  Input    : no arguments. One GET request to URL; only response.content is read.
  Selects  : every <h2 class="blog-title">, in page order. Other tags and classes
             are ignored; repeated titles are kept.
  Output   : prints "Python.org Blog Titles:", a blank line, "<n>. <title>" for
             each title (n starts at 1, title stripped of outer whitespace), a
             blank line, then "Blog titles saved to 'blog_titles.txt'."
  Mutation : creates or overwrites blog_titles.txt in the current folder with one
             stripped title per line. No titles -> an empty file.
  Returns  : nothing. This is a script: the code runs when the file is executed.
"""
import requests
from bs4 import BeautifulSoup

# URL to scrape data from
URL = "https://www.python.org/blogs/"

# Send a GET request to the URL
response = requests.get(URL)

# Parse the webpage content using BeautifulSoup
soup = BeautifulSoup(response.content, "html.parser")

# Find all the blog titles on the page
titles = soup.find_all('h2', class_='blog-title')

# Print each title found
print("Python.org Blog Titles:\n")
for i, title in enumerate(titles, start=1):
    print(f"{i}. {title.get_text(strip=True)}")

# Save the titles to a file
with open("blog_titles.txt", "w") as file:
    for title in titles:
        file.write(title.get_text(strip=True) + "\n")

print("\nBlog titles saved to 'blog_titles.txt'.")
     
   
     
     