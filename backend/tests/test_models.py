from datetime import datetime, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import (
    ApplicationField,
    CheckIn,
    Company,
    EvaluationResult,
    JobApplication,
    JobListing,
    MatchCriteria,
    User,
    UserProfile,
)


@pytest.fixture
def listing(db):
    listing = JobListing(title="Backend Engineer", required_skills=["python"])
    db.add(listing)
    db.flush()
    return listing


def evaluation(user, listing, **columns):
    return EvaluationResult(user_id=user.user_id, listing_id=listing.listing_id, **columns)


def test_email_is_unique_ignoring_case(db, user):
    db.add(User(name="Copy", email=user.email.upper()))
    with pytest.raises(IntegrityError):
        db.flush()


@pytest.mark.parametrize("score", [74, None])
def test_t_5_1_cannot_be_eligible_below_mmt(db, user, listing, score):
    db.add(evaluation(user, listing, match_score=score, auto_apply_eligible=True))
    with pytest.raises(IntegrityError):
        db.flush()


def test_score_of_75_can_be_eligible(db, user, listing):
    db.add(evaluation(user, listing, match_score=75, auto_apply_eligible=True))
    db.flush()


def test_t_5_2_passing_score_can_still_be_rejected(db, user, listing):
    db.add(evaluation(user, listing, match_score=90, auto_apply_eligible=False, failed_criteria=["salary"]))
    db.flush()


def test_null_company_score_stores_insufficient_data(db, user, listing):
    row = evaluation(user, listing, company_score=None)
    db.add(row)
    db.flush()
    assert row.company_score is None


@pytest.mark.parametrize("column", ["match_score", "resume_score", "company_score"])
@pytest.mark.parametrize("score", [-1, 101])
def test_scores_stay_between_0_and_100(db, user, listing, column, score):
    db.add(evaluation(user, listing, **{column: score}))
    with pytest.raises(IntegrityError):
        db.flush()


def test_user_cannot_lower_mmt_below_75(db, user):
    db.add(MatchCriteria(user_id=user.user_id, minimum_match_score=74))
    with pytest.raises(IntegrityError):
        db.flush()


@pytest.mark.parametrize("status", ["draft", "pending_review", "discarded"])
def test_nf_4_9_unapproved_application_cannot_be_submitted(db, user, listing, status):
    db.add(JobApplication(user=user, listing=listing, status=status, submission_status="submitted"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_approved_application_can_be_submitted(db, user, listing):
    db.add(JobApplication(user=user, listing=listing, status="approved", submission_status="submitted"))
    db.flush()


def test_unknown_status_is_rejected_by_the_database(db, user, listing):
    application = JobApplication(user=user, listing=listing)
    db.add(application)
    db.flush()
    with pytest.raises(IntegrityError):
        db.connection().exec_driver_sql(
            "UPDATE job_applications SET status = 'bogus' WHERE application_id = %s", (application.application_id,)
        )


def test_deleting_a_user_deletes_their_personal_data(db, user, listing):
    db.add_all(
        [
            UserProfile(user=user, skills=["python"]),
            evaluation(user, listing, match_score=80),
            JobApplication(user=user, listing=listing, fields=[ApplicationField(external_field_key="email", field_name="email")]),
            CheckIn(user_id=user.user_id, due_date=datetime.now(timezone.utc), user_feedback="One interview."),
        ]
    )
    db.flush()

    db.delete(user)
    db.flush()
    db.expire_all()

    for model in (UserProfile, EvaluationResult, JobApplication, ApplicationField, CheckIn):
        assert db.scalar(select(model)) is None
    assert db.get(JobListing, listing.listing_id) is not None


def test_resume_text_and_extracted_data_are_saved(db, user):
    profile = UserProfile(user=user, resume_text="Python developer", extracted_data={"skills": ["python"]})
    db.add(profile)
    db.flush()
    db.refresh(profile)
    assert profile.resume_text == "Python developer"
    assert profile.extracted_data == {"skills": ["python"]}


def test_same_external_job_is_saved_once(db):
    job = {"source": "greenhouse", "source_board_token": "acme", "external_job_id": "1"}
    db.add_all([JobListing(title="A", **job), JobListing(title="B", **job)])
    with pytest.raises(IntegrityError):
        db.flush()


def test_listings_without_an_external_id_do_not_clash(db):
    db.add_all([JobListing(title="A"), JobListing(title="A")])
    db.flush()


def test_labels_can_repeat_but_field_keys_cannot(db, user, listing):
    fields = [ApplicationField(external_field_key=key, field_name="Start date") for key in ("q1", "q2")]
    application = JobApplication(user=user, listing=listing, fields=fields)
    db.add(application)
    db.flush()
    application.fields.append(ApplicationField(external_field_key="q1", field_name="Other"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_application_reads_company_through_its_listing(db, user):
    listing = JobListing(title="Engineer", company=Company(name=f"Acme {user.user_id}"))
    application = JobApplication(user=user, listing=listing)
    db.add(application)
    db.flush()
    db.refresh(application)
    assert application.listing.company.name.startswith("Acme")
    assert application.created_at is not None


@pytest.mark.parametrize("second", ["pending", "failed"])
def test_user_has_one_open_checkin(db, user, second):
    now = datetime.now(timezone.utc)
    db.add_all([CheckIn(user_id=user.user_id, due_date=now, completion_status=s) for s in ("pending", second)])
    with pytest.raises(IntegrityError):
        db.flush()


def test_sent_checkin_does_not_block_a_new_one(db, user):
    now = datetime.now(timezone.utc)
    db.add_all([CheckIn(user_id=user.user_id, due_date=now, completion_status=s) for s in ("sent", "pending")])
    db.flush()
