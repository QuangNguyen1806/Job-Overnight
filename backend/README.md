# Job Overnight backend

## Database setup

Run these from `backend/`:

```bash
docker compose -f ../docker-compose.yml up -d --wait
python -m venv .venv && source .venv/bin/activate
pip install -r ../requirements.txt
alembic upgrade head
python -m pytest
```

Set `DATABASE_URL` to use a database other than the local Docker one.

To run the API, then open http://localhost:8000/docs to try the routes:

```bash
uvicorn app.main:app --reload
```

To send due check-ins every 30 minutes, put `RESEND_API_KEY` and `NOTIFICATION_EMAIL` (the sender) in `backend/.env`, then keep this running next to the API:

```bash
python -m app.services.checkin_worker
```

`FRONTEND_URL` sets the site that the link in the email opens.

After changing a model, create a migration, check the generated file, then apply it:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

To use the database from a service or route:

```python
from app.database import SessionLocal
from app.models import UserProfile

with SessionLocal() as db:
    profile = db.query(UserProfile).filter_by(user_id=user_id).one()
```
