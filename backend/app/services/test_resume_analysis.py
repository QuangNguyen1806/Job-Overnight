from pathlib import Path
import json

from .resume_analysis_service import ResumeAnalysisService


if __name__ == "__main__":

    BASE_DIR = Path(__file__).resolve().parent

    with open(
        BASE_DIR / "resume_data.json",
        "r",
        encoding="utf-8"
    ) as file:

        user_profile = json.load(file)

    job_url = input("Enter job listing URL: ").strip()

    service = ResumeAnalysisService()

    results = service.run(
        user_profile=user_profile,
        job_listing=job_url
    )

    print(json.dumps(results, indent=4))

    with open(
        BASE_DIR / "resume_analysis.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(results, file, indent=4)