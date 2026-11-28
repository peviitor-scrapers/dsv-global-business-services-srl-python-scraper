# DSV GLOBAL BUSINESS SERVICES S.R.L. - Python scraper

Scraper for the jobs of **DSV GLOBAL BUSINESS SERVICES S.R.L.** (CIF 27335130) published on
https://www.dsv.com/en/careers/job-search?query=&location=Romania

## How it works
1. Downloads the job list for Romania from dsv.com.
2. Opens every job page and reads its `JobPosting` data block (schema.org).
3. Keeps only Bucharest jobs (the Cluj-Napoca jobs belong to DSV ROAD S.R.L.).
4. Converts them to the peviitor format and, with `--upload`, sends them to the peviitor API.

## Run
    python scraper.py            # dry run, prints the jobs
    python scraper.py --upload   # sends the jobs to peviitor

## Tests
    python -m unittest discover tests -v