from datetime import datetime, timedelta, timezone
import hashlib
import json

import logging

logger = logging.getLogger(__name__)


def ai_result(response):
    """Turns a CompanyScoreResponse (or an equivalent dict) into the fields evaluateCompany returns."""
    data = response.model_dump() if hasattr(response, 'model_dump') else dict(response)
    score = data.get('company_score')
    if type(score) is not int or not 0 <= score <= 100:
        score = None
    categories = {k: v for k, v in (data.get('categories') or {}).items() if type(v) is int}
    return score, categories, data.get('confidence'), data.get('summary'), list(data.get('concerns') or [])


class CompanyEvaluationService:
    def __init__(self, review_provider=None, labor_provider=None, summarizer=None, ai_scorer=None):
        # ai_scorer(company, user_preferences) -> CompanyScoreResponse; used when there are too few reviews.
        self.review_provider, self.labor_provider, self.summarizer = review_provider, labor_provider, summarizer
        self.ai_scorer = ai_scorer
        self.cache = {}

    def analyzeReviews(self, company_reviews):
        ratings = {}
        for review in company_reviews:
            # Skip a malformed review instead of failing the whole company.
            review_ratings = review.get('ratings') if isinstance(review, dict) else None
            if not isinstance(review_ratings, dict):
                continue
            for key, value in review_ratings.items():
                if type(value) in (int, float) and 1 <= value <= 5:
                    ratings.setdefault(key, []).append(value)
        return {k: round(sum(v)/len(v)*20) for k,v in ratings.items() if len(v)>=3}

    def calculateAlignmentScore(self, company, user_preferences):
        ratings = self.analyzeReviews(company.employee_reviews or [])
        # No preferences set: score every category that has 3+ ratings.
        # Preferences set: only the ones that are true count, so all-false scores nothing.
        keys = [k for k, v in user_preferences.items() if v] if user_preferences else ratings
        breakdown = {k: ratings.get(k) for k in keys}
        # Categories without 3+ ratings stay in the breakdown as None but are left out of the score.
        values = [v for v in breakdown.values() if v is not None]
        return (round(sum(values)/len(values)) if values else None), breakdown

    def _cache_key(self, company, user_preferences):
        reviews = company.employee_reviews or []
        review_blob = json.dumps(
            reviews,
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        ).encode("utf-8")
        review_stamp = (
            f"{len(reviews)}:"
            f"{hashlib.sha256(review_blob).hexdigest()[:16]}"
        )
        preference_blob = json.dumps(
            user_preferences or {},
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        ).encode("utf-8")
        pref_hash = hashlib.sha256(preference_blob).hexdigest()[:16]
        return f"{company.company_id}:{pref_hash}:{review_stamp}"

    def evaluateCompany(self, company, user_preferences):
        from types import SimpleNamespace
        key = self._cache_key(company, user_preferences or {})
        now = datetime.now(timezone.utc)
        if key in self.cache and now-self.cache[key][0]<timedelta(days=7): return self.cache[key][1]
        try:
            reviews = self.review_provider(company) if self.review_provider else company.employee_reviews or []
            labor = self.labor_provider(company) if self.labor_provider else None
            score, breakdown = self.calculateAlignmentScore(SimpleNamespace(employee_reviews=reviews), user_preferences)
            result = dict(company_score=score, score_source='reviews' if score is not None else None, breakdown=breakdown, status='Insufficient Data' if score is None else 'Scored', labor=labor, summary=self.summarizer(reviews) if self.summarizer else None, warnings=[k for k,v in breakdown.items() if v is not None and v<60])
            # Without enough reviews, ask the AI model for an estimate. The DOL labor record is
            # reported separately (it feeds the auto-apply compliance check), not scored here.
            if score is None and self.ai_scorer:
                try:
                    estimate, categories, confidence, summary, concerns = ai_result(self.ai_scorer(company, user_preferences))
                except Exception:
                    logger.exception('AI company score failed')
                    result['warnings'].append('AI company score unavailable')
                    # Not cached, so the next evaluation tries again.
                    return result
                result.update(score_source='ai_estimate' if estimate is not None else None, confidence=confidence,
                              summary=summary or result['summary'],
                              warnings=[k for k, v in categories.items() if v < 60] + concerns)
                if estimate is not None:
                    result.update(company_score=estimate, breakdown=categories, status='Scored (AI estimate)')
        except Exception:
            return dict(company_score=None, status='Unavailable', labor=None, breakdown={}, summary=None, warnings=['Provider or review data unavailable'])
        self.cache[key]=(now,result)
        return result
