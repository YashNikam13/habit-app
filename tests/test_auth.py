from conftest import sign_up


def test_sign_up_logs_you_in(client):
    response = sign_up(client)
    assert b"Welcome, ann!" in response.data
    assert b"Log out" in response.data


def test_short_password_is_rejected(client, db):
    response = sign_up(client, password="short")
    assert b"Password must be at least 8 characters." in response.data
    assert db("SELECT * FROM users") == []


def test_username_must_be_unique(client):
    sign_up(client)
    client.post("/logout")
    response = sign_up(client)
    assert b"That username or email is already taken." in response.data


def test_password_is_stored_as_a_hash(user, db):
    stored = db("SELECT password_hash FROM users", one=True)["password_hash"]
    assert stored != "password1"
    assert stored.startswith("$argon2")


def test_wrong_password_is_rejected(user):
    user.post("/logout")
    response = user.post("/login", data={"username": "ann", "password": "wrongpass1"},
                         follow_redirects=True)
    assert b"Wrong username or password." in response.data


def test_log_in_and_log_out(user):
    user.post("/logout")
    response = user.post("/login", data={"username": "ann", "password": "password1"},
                         follow_redirects=True)
    assert b"Welcome back, ann!" in response.data
    response = user.post("/logout", follow_redirects=True)
    assert b"Log in" in response.data


def test_pages_need_you_to_be_logged_in(client):
    for page in ["/today/", "/goals/", "/habits/new", "/intentions/new", "/profile"]:
        response = client.get(page)
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]


def test_logging_out_needs_a_post(user):
    assert user.get("/logout").status_code == 405


def test_blank_username_is_rejected(client, db):
    client.post("/signup", data={"username": "   ", "email": "x@example.com",
                                 "full_name": "", "password": "password1"})
    assert db("SELECT * FROM users") == []


def test_csrf_token_is_required(app, client, db):
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post("/signup", data={"username": "ann", "email": "ann@example.com",
                                            "full_name": "", "password": "password1"})
    assert response.status_code == 400
    assert db("SELECT * FROM users") == []


def test_app_refuses_to_start_without_a_secret_key(monkeypatch):
    import pytest
    from app import create_app
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app()


def test_logging_out_shows_a_quote_once(user):
    from quotes import QUOTES
    page = user.post("/logout", follow_redirects=True).data.decode()
    assert any(text in page for text, author in QUOTES)
    page = user.get("/").data.decode()
    assert not any(text in page for text, author in QUOTES)
