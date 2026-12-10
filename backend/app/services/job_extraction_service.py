
import logging
import re
import time

import requests

from bs4 import BeautifulSoup
from urllib.parse import urlparse

logger = logging.getLogger("app.job_extraction")


class JobExtractionService:

    def extractGreenhouseJob(self, job_url):

        parsed_url = urlparse(job_url)

        if parsed_url.hostname not in (
            "job-boards.greenhouse.io",
            "boards.greenhouse.io"
        ):
            raise ValueError("Invalid Greenhouse hostname.")

        match = re.fullmatch(
            r"/([a-zA-Z0-9_-]+)/jobs/(\d+)/?",
            parsed_url.path
        )

        if not match:
            raise ValueError("Invalid Greenhouse job URL.")

        company_token, job_id = match.groups()

        api_url = (
            "https://boards-api.greenhouse.io/v1/boards/"
            f"{company_token}/jobs/{job_id}"
        )

        started = time.perf_counter()

        response = requests.get(
            api_url,
            timeout=20,
            allow_redirects=False
        )

        logger.info(
            "Greenhouse GET %s duration_ms=%.1f timeout_s=20",
            api_url,
            (time.perf_counter() - started) * 1000,
        )

        response.raise_for_status()

        if response.status_code != 200:
            raise ValueError("Unexpected API response.")

        job_data = response.json()

        description = BeautifulSoup(
            job_data.get("content") or "",
            "html.parser"
        ).get_text(separator="\n", strip=True)

        if not description:
            raise ValueError("Job description is empty.")

        return {
            "job_id": job_id,
            "company": job_data.get("company_name") or company_token,
            "title": job_data.get("title"),
            "location": job_data.get("location", {}).get("name"),
            "description": description,
            "url": job_url,
            "source": "greenhouse"
        }


    def extractJob(self, job_url):

        hostname = urlparse(job_url).hostname

        if hostname in (
            "job-boards.greenhouse.io",
            "boards.greenhouse.io"
        ):
            return self.extractGreenhouseJob(job_url)

        raise ValueError(
            "Unsupported job platform."
        )
