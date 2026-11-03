class ResumeAnalysisService:

    def analyzeResume(self, user_profile):
        skills = user_profile.get("skills", [])

        for experience in user_profile.get("experience", []):
            skills.update(experience.get("skills", []))

        for projects in user_profile.get("projects", []):
            skills.update(projects.get("skills", []))

        return {skill.lower() for skill in skills}    


    def compareRequirements(self, user_profile, job_listing):
        user_skills = self.analyzeResume(self, user_profile)

        company_requirements = {
            skill.lower()
            for skill in job_listing.get("skills", [])
        }

        matched = company_requirements & user_skills
        missing = company_requirements - user_skills

        return {
            "matching skills": matched,
            "missing skills": missing
        }
    def identifySkillGaps(self, user_profile, job_listing):
        pass

    def suggestImprovements(self, skill_gaps):
        pass