import uuid

import pytest
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User


@pytest.fixture
def db():
    with engine.connect() as connection, connection.begin() as transaction:
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def user(db):
    user = User(name="Test User", email=f"{uuid.uuid4()}@example.com")
    db.add(user)
    db.flush()
    return user
