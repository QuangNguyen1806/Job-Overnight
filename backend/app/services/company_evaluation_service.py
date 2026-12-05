from datetime import datetime, timedelta, timezone
import json

class CompanyEvaluationService:
    def __init__(self, review_provider=None, labor_provider=None, summarizer=None):
        self.review_provider, self.labor_provider, self.summarizer = review_provider, labor_provider, summarizer
        self.cache = {}

    def analyzeReviews(self, company_reviews):
        ratings = {}
        for review in company_reviews:
            for key, value in review.get('ratings', {}).items():
                if type(value) in (int, float) and 1 <= value <= 5:
                    ratings.setdefault(key, []).append(value)
        return {k: round(sum(v)/len(v)*20) for k,v in ratings.items() if len(v)>=3}

    def calculateAlignmentScore(self, company, user_preferences):
        ratings = self.analyzeReviews(company.employee_reviews or [])
        # Only preferences set to true count; with none, score every category that has 3+ ratings.
        wanted = [k for k, v in (user_preferences or {}).items() if v]
        breakdown = {k: ratings.get(k) for k in wanted or ratings}
        values = list(breakdown.values())
        return (round(sum(values)/len(values)) if values and None not in values else None), breakdown

    def evaluateCompany(self, company, user_preferences):
        from types import SimpleNamespace
        key = json.dumps([str(company.company_id), user_preferences, company.employee_reviews], sort_keys=True, default=str)
        now = datetime.now(timezone.utc)
        if key in self.cache and now-self.cache[key][0]<timedelta(days=7): return self.cache[key][1]
        try:
            reviews = self.review_provider(company) if self.review_provider else company.employee_reviews or []
            labor = self.labor_provider(company) if self.labor_provider else None
            score, breakdown = self.calculateAlignmentScore(SimpleNamespace(employee_reviews=reviews), user_preferences)
            result = dict(company_score=score, breakdown=breakdown, status='Insufficient Data' if score is None else 'Scored', labor=labor, summary=self.summarizer(reviews) if self.summarizer else None, warnings=[k for k,v in breakdown.items() if v is not None and v<60])
        except Exception:
            return dict(company_score=None, status='Unavailable', labor=None, breakdown={}, summary=None, warnings=['Provider or review data unavailable'])
        self.cache[key]=(now,result)
        return result
