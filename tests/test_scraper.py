import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scraper


LIST_HTML = """
<a href="/en/careers/job-search/joboffer/v2/credit-controller-bucuresti-134050-en_GB">Credit Controller</a>
<a href="/en/careers/job-search/joboffer/v2/credit-controller-bucuresti-134050-en_GB">Apply</a>
<a href="/en/careers/job-search/joboffer/v2/business-development-manager-cluj-napoca-133187-en_GB">BDM</a>
<a href="/en/careers/why-dsv">Why DSV</a>
"""

JOB_HTML = """
<html><head>
<script type="application/ld+json">
{
  "@type": "JobPosting",
  "title": "Credit Controller, Group Credit (M/F/D)",
  "description": "<p>Hybrid working mode (3 days in the office and 2 days from home)</p>
second line",
  "jobLocation": {"address": {"addressLocality": "Bucuresti", "addressCountry": "RO"}}
}
</script>
</head></html>
"""


def make_posting(locality="Bucuresti", description=""):
    return {
        "title": "Test job",
        "description": description,
        "jobLocation": {"address": {"addressLocality": locality}},
    }


class TestFindJobLinks(unittest.TestCase):
    def test_returns_full_urls_without_duplicates(self):
        links = scraper.find_job_links(LIST_HTML)
        self.assertEqual(len(links), 2)
        self.assertTrue(all(link.startswith("https://www.dsv.com/en/careers/") for link in links))

    def test_ignores_other_links(self):
        links = scraper.find_job_links(LIST_HTML)
        self.assertNotIn("https://www.dsv.com/en/careers/why-dsv", links)


class TestParseJobPosting(unittest.TestCase):
    def test_reads_json_block(self):
        posting = scraper.parse_job_posting(JOB_HTML)
        self.assertEqual(posting["title"], "Credit Controller, Group Credit (M/F/D)")

    def test_returns_none_without_block(self):
        self.assertIsNone(scraper.parse_job_posting("<html>no data</html>"))


class TestDetectWorkmode(unittest.TestCase):
    def test_hybrid(self):
        posting = make_posting(description="Hybrid working mode")
        self.assertEqual(scraper.detect_workmode(posting), "hybrid")

    def test_fully_remote(self):
        posting = make_posting(description="This is a fully remote role")
        self.assertEqual(scraper.detect_workmode(posting), "remote")

    def test_not_stated(self):
        posting = make_posting(description="We offer remote support to customers")
        self.assertIsNone(scraper.detect_workmode(posting))


class TestIsValid(unittest.TestCase):
    def test_bucharest_is_valid(self):
        self.assertTrue(scraper.is_valid(make_posting("Bucuresti")))

    def test_cluj_is_not_valid(self):
        self.assertFalse(scraper.is_valid(make_posting("Cluj-Napoca")))


class TestBuildJob(unittest.TestCase):
    def test_fields(self):
        job = scraper.build_job("https://example.com/job", make_posting(description="hybrid"))
        self.assertEqual(job["cif"], "27335130")
        self.assertEqual(job["location"], ["București"])
        self.assertEqual(job["workmode"], "hybrid")
        self.assertRegex(job["date"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_no_workmode_when_not_stated(self):
        job = scraper.build_job("https://example.com/job", make_posting())
        self.assertNotIn("workmode", job)


if __name__ == "__main__":
    unittest.main()