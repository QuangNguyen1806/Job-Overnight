import uuid
from types import SimpleNamespace as N

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.database import get_db
from app.routers import resume_routes
from app.routers.integration_auth import current_user_id
from app.services.resume_tailoring_service import ResumeTailoringService

RESUME = 'Jane Doe\nSkills: Excel, Python\nBuilt a Python ETL project'
LISTING_ID = uuid.uuid4()


class FakeDB:
    def __init__(self, profile, listing):
        self.profile, self.listing = profile, listing

    def scalar(self, _query):
        return self.profile

    def get(self, _model, listing_id):
        return self.listing if listing_id == LISTING_ID else None


def make_client(profile, listing, formatter):
    app = FastAPI()
    app.include_router(resume_routes.router)
    app.dependency_overrides[get_db] = lambda: FakeDB(profile, listing)
    app.dependency_overrides[current_user_id] = lambda: uuid.uuid4()
    app.dependency_overrides[resume_routes.get_tailoring_service] = lambda: ResumeTailoringService(formatter)
    return TestClient(app)


@pytest.fixture
def profile():
    return N(resume_text=RESUME, extracted_data={'name': 'Jane Doe'})


@pytest.fixture
def listing():
    return N(title='Data Engineer', description=None, required_skills=['Python'], location=None)


def test_tailor_returns_reordered_resume(profile, listing):
    tailored = 'Jane Doe\nBuilt a Python ETL project\nSkills: Excel, Python'
    response = make_client(profile, listing, lambda *_: tailored).post(f'/api/resume/listings/{LISTING_ID}/tailor')
    assert response.status_code == 200
    body = response.json()
    assert body['tailored_resume'] == tailored
    assert body['highlighted_skills'] == ['Python']
    assert body['status'] == 'pending_review'


def test_tailor_rejects_invented_content_with_422(profile, listing):
    response = make_client(profile, listing, lambda *_: 'Jane Doe\nPhD in Physics').post(f'/api/resume/listings/{LISTING_ID}/tailor')
    assert response.status_code == 422
    assert response.json()['detail'] == 'Output adds content not in the original resume'


def test_tailor_unknown_listing_is_404(profile, listing):
    response = make_client(profile, listing, lambda text, _: text).post(f'/api/resume/listings/{uuid.uuid4()}/tailor')
    assert response.status_code == 404


def test_tailor_without_stored_resume_is_404(listing):
    response = make_client(None, listing, lambda text, _: text).post(f'/api/resume/listings/{LISTING_ID}/tailor')
    assert response.status_code == 404
