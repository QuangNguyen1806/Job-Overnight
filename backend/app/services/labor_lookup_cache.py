import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from app.models import LaborLookup

logger = logging.getLogger(__name__)


def lookup_key(company):
    """The cache key for a company: its name and state, case and spacing ignored."""
    name = " ".join(str(getattr(company, "name", "") or "").lower().split())
    if not name:
        return None
    state = str(getattr(company, "state", "") or "").strip().upper()
    return f"{name}|{state}"


class CachedLaborProvider:
    """Wraps a labor provider and saves each answer in the labor_lookups table.

    A saved answer younger than max_age is returned without calling the provider.
    Failed lookups (status 'unavailable', such as a rate limit) are not saved, so they
    are retried next time. If the cache table cannot be read or written, the lookup still
    goes to the provider: the cache only saves requests, it never blocks a lookup.
    """

    def __init__(self, provider, session_factory=None, max_age=timedelta(days=7)):
        if session_factory is None:
            from app.database import SessionLocal
            session_factory = SessionLocal
        self.provider, self.session_factory, self.max_age = provider, session_factory, max_age

    def __call__(self, company):
        key = lookup_key(company)
        if key is None:
            return self.provider(company)
        now = datetime.now(timezone.utc)
        try:
            with self.session_factory() as db:
                saved = db.get(LaborLookup, key)
                if saved is not None and now - saved.fetched_at < self.max_age:
                    return saved.result
        except SQLAlchemyError:
            logger.exception("Could not read the labor lookup cache")
        result = self.provider(company)
        if isinstance(result, dict) and result.get("status") != "unavailable":
            try:
                with self.session_factory() as db:
                    db.execute(insert(LaborLookup).values(lookup_key=key, result=result, fetched_at=now)
                               .on_conflict_do_update(index_elements=["lookup_key"],
                                                      set_={"result": result, "fetched_at": now}))
                    db.commit()
            except SQLAlchemyError:
                logger.exception("Could not save to the labor lookup cache")
        return result
