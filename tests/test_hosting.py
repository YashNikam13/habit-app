from conftest import sign_up
from db import execute


def count_users(app):
    # A fresh app context per call, so no connection stays open and blocks DROP TABLE.
    from db import query
    with app.app_context():
        return len(query("SELECT * FROM users"))


def test_setup_db_creates_tables_then_keeps_data(app, client):
    sign_up(client)
    runner = app.test_cli_runner()
    assert "upgraded" in runner.invoke(args=["setup-db"]).output
    assert count_users(app) == 1
    with app.app_context():
        execute("DROP TABLE zeus_outfit, zeus_owned, habit_completions, habits, intentions, goals, users")
    assert "created" in runner.invoke(args=["setup-db"]).output
    assert count_users(app) == 0


def test_production_mode_uses_secure_cookies(monkeypatch):
    from app import create_app
    monkeypatch.setenv("PRODUCTION", "1")
    assert create_app().config["SESSION_COOKIE_SECURE"] is True


def test_pages_send_security_headers(client):
    response = client.get("/")
    csp = response.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    # HSTS is only sent when hosted behind HTTPS.
    assert "Strict-Transport-Security" not in response.headers


def test_production_mode_sends_hsts(monkeypatch):
    from app import create_app
    monkeypatch.setenv("PRODUCTION", "1")
    response = create_app().test_client().get("/")
    assert response.headers["Strict-Transport-Security"] == "max-age=31536000"
