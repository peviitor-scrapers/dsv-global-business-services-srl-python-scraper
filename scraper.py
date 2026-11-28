"""Scraper for DSV GLOBAL BUSINESS SERVICES S.R.L. (CIF 27335130) jobs from dsv.com."""

import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

CIF = "27335130"
COMPANY = "DSV GLOBAL BUSINESS SERVICES S.R.L."
BASE_URL = "https://www.dsv.com"
LIST_URL = BASE_URL + "/en/careers/job-search?query=&location=Romania"
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "dsv-global-business-services-srl-python-scraper"
JOB_POSTING_PATTERN = r'<script type="application/ld\+json">(.*?)</script>'
TARGET_LOCALITY = (
    "Bucuresti"  # DSV GBS is in Bucharest; Cluj-Napoca jobs belong to DSV ROAD
)
JOB_LINK_PATTERN = r'href="(/en/careers/job-search/joboffer/v2/[^"]+)"'


def fetch_html(url):
    """Download a web page and return it as text."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    response = urllib.request.urlopen(request, timeout=60).read()
    return response.decode("utf-8")


def find_job_links(html):
    """Return the full URLs of all job offers found on the list page."""
    paths = re.findall(JOB_LINK_PATTERN, html)
    return sorted(set(BASE_URL + path for path in paths))


def parse_job_posting(html):
    """Extract the JobPosting data block from a job page."""
    match = re.search(JOB_POSTING_PATTERN, html, flags=re.DOTALL)
    if not match:
        return None
    return json.loads(match.group(1), strict=False)


def get_locality(posting):
    """Return the city written in the JobPosting, e.g. 'Bucuresti'."""
    return posting["jobLocation"]["address"]["addressLocality"]


def detect_workmode(posting):
    """Find the work mode in the job description, or None if it isn't stated."""
    text = posting.get("description", "").lower()
    if "hybrid" in text:
        return "hybrid"
    if "fully remote" in text or "100% remote" in text:
        return "remote"
    return None


def is_valid(posting):
    """Keep only DSV GBS jobs, i.e. jobs located in Bucharest."""
    return get_locality(posting) == TARGET_LOCALITY


def build_job(url, posting):
    """Convert one JobPosting into the peviitor format."""
    job = {
        "url": url,
        "title": posting["title"],
        "company": COMPANY,
        "cif": CIF,
        "location": ["București"],
        "status": "scraped",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    workmode = detect_workmode(posting)
    if workmode:
        job["workmode"] = workmode
    return job


def upload(jobs):
    """Send the jobs to peviitor and return the API's answer."""
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        UPLOAD_URL,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    return urllib.request.urlopen(request, timeout=60).read().decode("utf-8")


def main():
    html = fetch_html(LIST_URL)
    peviitor_jobs = []
    skipped = 0

    for link in find_job_links(html):
        posting = parse_job_posting(fetch_html(link))
        if posting and is_valid(posting):
            peviitor_jobs.append(build_job(link, posting))
        else:
            skipped += 1

    print("Valid:", len(peviitor_jobs), "| Skipped:", skipped)
    print(json.dumps(peviitor_jobs, indent=2, ensure_ascii=False))

    if "--upload" in sys.argv:
        if peviitor_jobs:
            print("Uploading...")
            print(upload(peviitor_jobs))
        else:
            print("No valid jobs - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")


if __name__ == "__main__":
    main()
