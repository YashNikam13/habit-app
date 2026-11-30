import os

import pytest

os.environ["DATABASE_URL"] = "postgresql://habit:habit@localhost:5432/habit_app_test"

from app import create_app
from db import execute, query


@pytest.fixture
def app():
    app = create_app()
    app.config["TESTING"] = True
    with app.app_context():
        with app.open_resource("schema.sql") as f:
            execute(f.read().decode("utf-8"))
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def sign_up(client, username="ann", password="password1"):
    return client.post("/signup", data={
        "username": username,
        "email": f"{username}@example.com",
        "full_name": "",
        "password": password,
    }, follow_redirects=True)


@pytest.fixture
def user(client):
    sign_up(client)
    return client


@pytest.fixture
def db(app):
    with app.app_context():
        yield query