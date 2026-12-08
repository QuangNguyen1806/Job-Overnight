import re
import unicodedata
from pydantic import BaseModel

from app.prompts import resume_tailoring_prompt
from difflib import SequenceMatcher


_JUNK = re.compile(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ue000-\uf8ff]")


def _clean_resume_text(value: str) -> str:

    # Remove invisible null characters.
    value = value.replace("\x00", "")

    # Convert PDF-specific bullet characters.
    value = value.replace("\uf0b7", "•")

    # Drop control characters and icon-font glyphs (private use area) from PDFs.
    value = _JUNK.sub("", value)

    # Normalize Unicode representations.
    value = unicodedata.normalize("NFC", value)

    return value



def _normalize(value: str) -> str:

    # Remove null characters and normalize Unicode.
    value = _clean_resume_text(value)

    # Remove leading bullet point characters.
    value = re.sub(
        r"^\s*[\uf0b7•●○▪■◦‣∙]+\s*",
        "",
        value
    )

    # Normalize quotation marks and apostrophes.
    value = value.translate(str.maketrans({
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
    }))

    # Compare on ASCII letters and digits only, so icon glyphs that PDFs turn
    # into symbols (# § ï) or punctuation the AI tidies don't fail a line.
    value = re.sub(r"[^a-z0-9]+", " ", value.lower())

    return value.strip()

def _skill_pattern(skill):
    return r'(?<!\w)' + re.escape(skill) + r'(?!\w)'


def _required_skills(job_listing):
    skills = job_listing.get('required_skills') if isinstance(job_listing, dict) else getattr(job_listing, 'required_skills', None)
    return [s for s in skills or [] if isinstance(s, str) and s]


class ResumeTailoringService:
    """Builds a job-specific version of a resume without changing its facts.

    The formatter receives (resume_text, job_listing) and returns either the
    tailored resume text or an object/dict with tailored_resume,
    highlighted_skills and highlighted_experience. By default it calls the
    AI prompt in app.prompts.resume_tailoring_prompt.
    """

    def __init__(self, formatter=None):
        self.formatter = formatter

    def highlightResume(self, user_profile, job_listing):

        resume = _clean_resume_text(
            user_profile.resume_text or ''
        )

        return [
            s for s in _required_skills(job_listing)
            if re.search(_skill_pattern(s), resume, re.I)
        ]

    def highlightRelevantExperience(
        self,
        user_profile,
        job_listing
    ):
        resume = _clean_resume_text(
            user_profile.resume_text or ''
        )

        skills = self.highlightResume(
            user_profile,
            job_listing
        )

        return [
            line
            for line in resume.splitlines()
            if any(
                re.search(_skill_pattern(s), line, re.I)
                for s in skills
            )
        ]

    # def validateOutput(self, originalResume, tailoredResume):
    #     """Lines may be reordered or dropped, but each must exist in the original."""
    #     original = {_normalize(s) for s in originalResume.splitlines() if s.strip()}
    #     tailored = [_normalize(s) for s in tailoredResume.splitlines() if s.strip()]
    #     return bool(tailored) and all(line in original for line in tailored)

    def validateOutput(self, originalResume, tailoredResume):
        original = {
            _normalize(line)
            for line in originalResume.splitlines()
            if _normalize(line)
        }

        tailored = [
            _normalize(line)
            for line in tailoredResume.splitlines()
            if _normalize(line)
        ]

        invalid_lines = [
            line
            for line in tailored
            if line not in original
        ]

        if invalid_lines:

            print("\n=== RESUME VALIDATION DIAGNOSTICS ===")

            for line in invalid_lines:

                closest = max(
                    original,
                    key=lambda s: SequenceMatcher(
                        None, line, s
                    ).ratio(),
                    default=""
                )

                similarity = SequenceMatcher(
                    None, line, closest
                ).ratio()

                print(f"\nAI output:  {repr(line)}")
                print(f"Original:   {repr(closest)}")
                print(f"Similarity: {similarity:.2%}")

            print("\n====================================")

        return bool(tailored) and not invalid_lines
    def _format(self, original, job_listing):
        formatter = self.formatter or resume_tailoring_prompt.tailor_resume_prompt
        output = formatter(original, job_listing)
        if isinstance(output, BaseModel):
            output = output.model_dump()
        if isinstance(output, str):
            return output, [], []
        if isinstance(output, dict):
            return output.get('tailored_resume'), output.get('highlighted_skills') or [], output.get('highlighted_experience') or []
        return None, [], []

    
    def reformatResume(self, user_profile, job_listing):

        # Retrieve and clean the stored resume.
        original = _clean_resume_text(
            user_profile.resume_text or ''
        )

        if not original.strip():
            raise ValueError(
                'Resume is empty or unreadable'
            )

        try:
            tailored, ai_skills, ai_experience = (
                self._format(original, job_listing)
            )

        except Exception as exc:
            raise ValueError(
                'Formatter unavailable; original preserved'
            ) from exc

        # Verify that the AI returned text.
        if not isinstance(tailored, str):
            raise ValueError(
                'Formatter returned invalid resume text'
            )

        # Remove invisible characters from the AI response.
        tailored = _clean_resume_text(tailored)

        # Validate against the original resume.
        if not self.validateOutput(original, tailored):
            raise ValueError(
                'Output adds content not in the original resume'
            )

        tailored = '\n'.join(
            s.rstrip()
            for s in tailored.splitlines()
        ).strip()

        # Verify AI-highlighted skills.
        matched_skills = self.highlightResume(
            user_profile,
            job_listing
        )

        matched_lower = {
            s.lower()
            for s in matched_skills
        }

        skills = [
            s for s in ai_skills
            if isinstance(s, str)
            and s.lower() in matched_lower
        ] or matched_skills

        # Verify AI-highlighted experience.
        original_lines = {
            _normalize(s)
            for s in original.splitlines()
            if s.strip()
        }

        experience = [
            _clean_resume_text(s).strip()
            for s in ai_experience
            if isinstance(s, str)
            and s.strip()
            and _normalize(s) in original_lines
        ] or self.highlightRelevantExperience(
            user_profile,
            job_listing
        )

        return dict(
            tailored_resume=tailored,
            highlighted_skills=skills,
            highlighted_experience=experience,
            status='pending_review'
        )


    def generateTailoredResume(self, user_profile, job_listing):
        return self.reformatResume(user_profile, job_listing)
