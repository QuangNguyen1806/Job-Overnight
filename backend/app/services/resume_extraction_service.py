
import re
import json
import pymupdf
import phonenumbers
import unicodedata

from pathlib import Path
from urllib.parse import urlsplit

from app.prompts.resume_prompt import extract_ai_details
from app.services.resume_tailoring_service import _clean_resume_text
from app.prompts.schema import Resume


class ResumeExtractionService:

    EMAIL_PATTERN = re.compile(
        r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    )

    URL_PATTERN = re.compile(
        r"(?:https?://|www\.|linkedin\.com/|github\.com/)"
        r"[^\s<>\"']+",
        re.IGNORECASE
    )

    def __init__(self, default_region=None):
        self.default_region = default_region

    # --------------------------------------------------
    # 1. Extract PDF text and embedded hyperlinks
    # --------------------------------------------------

    def extract_pdf_content(self, file_path):

        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"Resume not found: {path}"
            )

        pages = []
        hyperlinks = []

        with pymupdf.open(path) as doc:

            for page in doc:

                pages.append(
                    page.get_text("text", sort=True)
                )

                for link in page.get_links():

                    uri = link.get("uri")

                    if uri:
                        hyperlinks.append(uri)

        text = unicodedata.normalize(
            "NFC",
            "\n".join(pages)
                .replace("\x00", "")
                .replace("\uf0b7", "•")
        )
        text = _clean_resume_text(text)

        if not text.strip():
            raise ValueError(
                "No extractable text found in resume."
            )

        return {
            "text": text,
            "hyperlinks": list(dict.fromkeys(hyperlinks))
        }

    # --------------------------------------------------
    # 2. Extract emails
    # --------------------------------------------------

    def extract_emails(self, text, hyperlinks):

        emails = self.EMAIL_PATTERN.findall(text)

        for link in hyperlinks:

            if link.lower().startswith("mailto:"):

                emails.extend(
                    self.EMAIL_PATTERN.findall(link)
                )

        return list(dict.fromkeys(emails))

    # --------------------------------------------------
    # 3. Extract and normalize phone numbers
    # --------------------------------------------------

    def extract_phones(self, text, hyperlinks):

        phone_text = text + "\n" + "\n".join(
            link[4:]
            for link in hyperlinks
            if link.lower().startswith("tel:")
        )

        phones = []

        for match in phonenumbers.PhoneNumberMatcher(
            phone_text,
            self.default_region
        ):

            number = match.number

            if not phonenumbers.is_valid_number(number):
                continue

            phone = {
                "number": phonenumbers.format_number(
                    number,
                    phonenumbers.PhoneNumberFormat.E164
                ),
                "national_number": str(
                    number.national_number
                ),
                "region": phonenumbers.region_code_for_number(
                    number
                ),
                "country_code": f"+{number.country_code}",
                "original": match.raw_string
            }

            if not any(
                p["number"] == phone["number"]
                for p in phones
            ):
                phones.append(phone)

        return phones

    # --------------------------------------------------
    # 4. Extract URLs
    # --------------------------------------------------

    def extract_urls(self, text, hyperlinks):

        urls = self.URL_PATTERN.findall(text)

        urls.extend(hyperlinks)

        cleaned_urls = []

        for url in urls:

            url = url.strip().rstrip(".,;)]}")

            if url.lower().startswith(
                ("mailto:", "tel:")
            ):
                continue

            if not url.lower().startswith(
                ("https://", "http://")
            ):

                if ":" in url:
                    continue

                url = "https://" + url

            parsed = urlsplit(url)

            if not parsed.hostname:
                continue

            if url not in cleaned_urls:
                cleaned_urls.append(url)

        return cleaned_urls

    # --------------------------------------------------
    # 5. Perform normal Python extraction
    # --------------------------------------------------

    def extract_basic_details(self, text, hyperlinks):

        emails = self.extract_emails(
            text,
            hyperlinks
        )

        phones = self.extract_phones(
            text,
            hyperlinks
        )

        urls = self.extract_urls(
            text,
            hyperlinks
        )

        linkedin = []
        github = []

        for url in urls:

            parsed = urlsplit(url)

            host = (parsed.hostname or "").lower()
            path = parsed.path.strip("/")

            if (
                host == "linkedin.com"
                or host.endswith(".linkedin.com")
            ) and path.startswith("in/"):

                linkedin.append(url)

            if (
                host in ("github.com", "www.github.com")
                and len(path.split("/")) == 1
                and path
            ):

                github.append(url)

        return {
            "emails": emails,
            "phones": phones,
            "linkedin": linkedin,
            "github": github,
            "urls": urls
        }

    # --------------------------------------------------
    # 7. Validate extracted contact information
    # --------------------------------------------------

    def validate_contact_details(
        self,
        resume,
        basic_details
    ):

        data = resume.model_dump()

        # Validate email

        email_lookup = {
            email.lower(): email
            for email in basic_details["emails"]
        }

        ai_email = data.get("email")

        if ai_email:

            data["email"] = email_lookup.get(
                ai_email.strip().lower()
            )

        # Validate phone number

        ai_phone = data.get("phone")

        matched_phone = None

        if ai_phone:

            try:

                parsed_phone = phonenumbers.parse(
                    ai_phone,
                    self.default_region
                )

                normalized_phone = (
                    phonenumbers.format_number(
                        parsed_phone,
                        phonenumbers.PhoneNumberFormat.E164
                    )
                )

                for phone in basic_details["phones"]:

                    if phone["number"] == normalized_phone:

                        matched_phone = phone
                        break

            except phonenumbers.NumberParseException:
                pass

        if matched_phone:

            data["phone"] = matched_phone["number"]

            # Populate these fields if they exist
            # in the Resume schema.

            if "phone_region" in Resume.model_fields:

                data["phone_region"] = (
                    matched_phone["region"]
                )

            if "phone_country_code" in Resume.model_fields:

                data["phone_country_code"] = (
                    matched_phone["country_code"]
                )

        else:

            data["phone"] = None

            if "phone_region" in Resume.model_fields:
                data["phone_region"] = None

            if "phone_country_code" in Resume.model_fields:
                data["phone_country_code"] = None

        # Validate profile URLs

        url_sources = {
            "linkedin": basic_details["linkedin"],
            "github": basic_details["github"],
            "portfolio": basic_details["urls"]
        }

        for field, urls in url_sources.items():

            value = data.get(field)

            if not value:
                continue

            candidates = {
                self.normalize_url(url): url
                for url in urls
            }

            data[field] = candidates.get(
                self.normalize_url(value)
            )

        return Resume.model_validate(data)

    # --------------------------------------------------
    # 8. Normalize URLs for comparison
    # --------------------------------------------------

    @staticmethod
    def normalize_url(url):

        url = url.strip()

        if not url.lower().startswith(
            ("https://", "http://")
        ):
            url = "https://" + url

        parsed = urlsplit(url)

        host = (parsed.hostname or "").lower()

        host = host.removeprefix("www.")

        path = parsed.path.rstrip("/")

        return host + path + (
            "?" + parsed.query
            if parsed.query
            else ""
        )

    # --------------------------------------------------
    # 9. Main extraction pipeline
    # --------------------------------------------------

    def extract_resume(self, file_path):

        print("Extracting PDF content...")

        content = self.extract_pdf_content(file_path)

        print("Extracting basic contact information...")

        basic_details = self.extract_basic_details(
            content["text"],
            content["hyperlinks"]
        )

        print("Performing AI extraction...")

        resume = extract_ai_details(
            resume_text=content["text"],
            hyperlinks=content["hyperlinks"],
            basic_details=basic_details
        )

        print("Validating extracted information...")

        resume = self.validate_contact_details(
            resume,
            basic_details
        )

        return resume

    # --------------------------------------------------
    # 10. Save extracted resume
    # --------------------------------------------------

    def save_resume(self, resume, output_path):

        path = Path(output_path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        path.write_text(
            resume.model_dump_json(indent=4),
            encoding="utf-8"
        )

        print(f"Resume data saved to: {path}")

    # --------------------------------------------------
    # 11. Execute complete service
    # --------------------------------------------------

    def run(self, file_path, output_path=None):

        resume = self.extract_resume(file_path)

        if output_path is not None:

            self.save_resume(
                resume,
                output_path
            )

        return resume.model_dump(mode="json")


if __name__ == "__main__":

    BASE_DIR = Path(__file__).resolve().parent

    resume_path = BASE_DIR / "resume.pdf"

    output_path = BASE_DIR / "resume_data.json"

    service = ResumeExtractionService(
        default_region="US"
    )

    resume_details = service.run(
        resume_path,
        output_path
    )

    print(
        json.dumps(
            resume_details,
            indent=4,
            ensure_ascii=False
        )
    )

    print("\nResume extraction completed successfully.")
