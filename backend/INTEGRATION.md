# Integration patch — resume and notifications

Copy the files in this archive into the existing backend, preserving paths. Review the diff with teammates first. The archive excludes original PDFs, personal JSON, logs, caches and unrelated source files. Do not overwrite newer teammate changes blindly.

## Local setup
From backend: activate your venv, install `pip install -r requirements.txt`, merge `.env.integration.example` into your local `.env` (never commit keys), and set a real test DATABASE_URL. Run `alembic upgrade head` after DB teammate approves revision 0002_resume_records (adjust down_revision if their branch has newer migrations). Run `python -m uvicorn app.main:app --reload` on loopback. Swagger: http://localhost:8000/docs. The existing application router is opt-in via ENABLE_APPLICATION_ROUTES=1; empty job router is not imported. Teammates should register their own finished routers.

## Identity contract
All resume and check-in routes require X-User-ID in local development with ALLOW_DEV_IDENTITY=1. Use an existing test user UUID. This is NOT authentication. It is disabled by default and rejects non-loopback peers. Never enable it on a deployed server or behind a proxy. Replace current_user_id with the team's verified session/JWT dependency before deployment. CORS is not authentication.

## Resume API
Existing stateless POST /api/resume/extract (multipart file), /analyze (user_profile JSON), /compare (user_profile and job_listing), /full-analysis (same, optional job_listing) retain response shapes. New persistent routes under /api/resume:
- POST /profile multipart file: extract and replace current resume, store PDF and JSON, return resume_id, filename, profile, updated_at, analysis (null initially).
- GET /profile: same response; 404 if absent.
- PUT /profile: full Resume JSON (use returned profile), updates editable data and invalidates cached analysis. Original PDF and extraction unchanged.
- GET /profile/file: authenticated PDF attachment.
- DELETE /profile: 204, clears resume and mirrored profile fields.
- POST /profile/analyze: uses stored profile and caches general analysis.
- POST /profile/compare: body {"job_listing": URL or object}; uses stored profile, returns comparison without persisting it. Null match scores mean not assessed.

One current resume per user; replacing it overwrites previous original and extraction. BYTEA chosen for bounded 5 MiB MVP uploads, not object storage. Existing user_profiles fields mirrored; full JSON is in resume_records.profile_data. Coordinate source of truth with DB teammate. No job evaluation rows written: teammate owns those and listing identity. Comparison persistence, resume version history, concurrent update protection, provider error mapping, upload limits at reverse proxy, retention/backups and encryption policy remain outstanding. AI receives resume data; obtain appropriate user consent. Do not use real applicant data in tests.

## Check-ins
Existing five routes retained, no /api prefix. Supply X-User-ID matching path owner. POST /users/{user_id}/checkins body {} or frequency_in_days; GET same path returns history; PUT /users/{user_id}/checkins/frequency body frequency_in_days 1–365; GET /checkins/{id}; POST /checkins/{id}/feedback body feedback (returns NEXT check-in). Email link frontend /check-ins/{id}. Worker defaults to simulation and rollback: python -m app.services.checkin_worker --dry-run. Real delivery: --send (test DB only initially; sends all due general check-ins). Schedule externally; no public send endpoint. General check-ins filter application_id NULL. Recurrence waits for feedback. DB teammate still needs partial unique index for active general check-ins and worker locking/idempotency/retry policy. Status email now resolves listing/company; trigger belongs to application teammate.

## Verification
Run python -m pytest app/services/test_notification_service.py app/services/test_resume_analysis.py. These are offline unit tests, not DB integration tests. Test actual migration, upload, edit, download, analysis, comparison, deletion, cross-user denial, check-in schedule/frequency/feedback, worker dry-run and real test delivery with PostgreSQL and configured providers. No live DB or provider was available during patch creation. Dependency install was blocked in the sandbox. Original dependency pins retained; verify availability in your environment.
