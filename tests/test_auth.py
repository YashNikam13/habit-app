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
    response = user.post("/logout")
    assert response.headers["Location"].endswith("/goodbye")
    page = user.get("/goodbye").data.decode()
    assert "See you soon, ann!" in page
    assert any(text in page for text, author in QUOTES)
    # Refreshing the goodbye page, or going home, shows no quote again.
    assert user.get("/goodbye").status_code == 302
    page = user.get("/").data.decode()
    assert not any(text in page for text, author in QUOTES)


def test_goodbye_page_sums_up_the_day(user):
    from test_features import add_habit
    add_habit(user, title="Stretch", cue="", goal_id="")
    add_habit(user, title="Read", cue="", goal_id="")
    user.post("/today/habit/1/done")
    page = user.post("/logout", follow_redirects=True).data.decode()
    assert "Today you finished <strong>1 of 2</strong> tasks." in page


def test_goodbye_page_needs_a_logout_first(client):
    assert client.get("/goodbye").status_code == 302


def wrong_login(client):
    return client.post("/login", data={"username": "ann", "password": "wrongpass1"},
                       follow_redirects=True)


def test_account_locks_after_five_wrong_passwords(user, db):
    user.post("/logout")
    for _ in range(5):
        wrong_login(user)
    response = user.post("/login", data={"username": "ann", "password": "password1"},
                         follow_redirects=True)
    assert b"Too many wrong passwords" in response.data
    assert b"Welcome back" not in response.data


def test_lock_ends_after_the_wait(user, db):
    user.post("/logout")
    for _ in range(5):
        wrong_login(user)
    from db import execute
    with user.application.app_context():
        execute("UPDATE users SET locked_until = now() - interval '1 minute'")
    response = user.post("/login", data={"username": "ann", "password": "password1"},
                         follow_redirects=True)
    assert b"Welcome back, ann!" in response.data


def test_correct_login_resets_the_count(user, db):
    user.post("/logout")
    for _ in range(4):
        wrong_login(user)
    user.post("/login", data={"username": "ann", "password": "password1"})
    assert db("SELECT failed_logins FROM users", one=True)["failed_logins"] == 0


def test_delete_account_needs_the_right_password(user, db):
    response = user.post("/profile/delete", data={"password": "wrongpass1"},
                         follow_redirects=True)
    assert b"has not been deleted" in response.data
    assert len(db("SELECT * FROM users")) == 1


def test_delete_account_removes_all_data(user, db):
    from test_features import add_goal, add_habit, add_intention
    add_goal(user)
    add_habit(user)
    add_intention(user)
    user.post("/today/habit/1/done")
    response = user.post("/profile/delete", data={"password": "password1"},
                         follow_redirects=True)
    assert b"all your data have been deleted" in response.data
    for table in ["users", "goals", "habits", "intentions", "habit_completions"]:
        assert db(f"SELECT * FROM {table}") == []
    assert user.get("/today/").status_code == 302


def test_missing_page_shows_friendly_404(user):
    response = user.get("/goals/999/edit")
    assert response.status_code == 404
    assert b"Page not found" in response.data
    assert b"Back to today" in response.data


def test_expired_form_shows_friendly_message(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post("/login", data={"username": "ann", "password": "password1"})
    assert response.status_code == 400
    assert b"This form has expired" in response.data


def change_password(client, new, current):
    return client.post("/profile", data={"email": "ann@example.com", "full_name": "",
                                         "new_password": new, "current_password": current},
                       follow_redirects=True)


def test_changing_password_needs_the_current_password(user, client):
    # Someone at an unattended logged-in computer must not be able to take over the account.
    response = change_password(user, "takeover123", current="")
    assert b"Your current password is wrong" in response.data
    response = change_password(user, "takeover123", current="guess1234")
    assert b"Your current password is wrong" in response.data
    user.post("/logout")
    assert b"Wrong username or password" in client.post(
        "/login", data={"username": "ann", "password": "takeover123"}, follow_redirects=True).data


def test_changing_password_works_with_the_current_password(user, client):
    response = change_password(user, "brandnew123", current="password1")
    assert b"Your details have been saved." in response.data
    user.post("/logout")
    response = client.post("/login", data={"username": "ann", "password": "brandnew123"},
                           follow_redirects=True)
    assert b"Welcome back" in response.data


def test_guessing_the_current_password_locks_the_account(user, db):
    for _ in range(5):
        change_password(user, "takeover123", current="wrongguess")
    response = change_password(user, "takeover123", current="password1")
    assert b"Too many wrong passwords" in response.data
    assert db("SELECT locked_until > now() AS locked FROM users", one=True)["locked"]


def test_sign_up_keeps_what_was_typed_after_an_error(client):
    page = client.post("/signup", data={"username": "keepme", "email": "keep@example.com",
                                        "full_name": "Kee", "password": "short"}).get_data(as_text=True)
    assert "Password must be at least 8 characters." in page
    assert 'value="keepme"' in page and 'value="keep@example.com"' in page
    assert 'value="short"' not in page  # the password is never sent back


def test_wrong_password_keeps_the_username(client):
    sign_up(client)
    client.post("/logout")
    page = client.post("/login", data={"username": "ann", "password": "wrong-pass"}).get_data(as_text=True)
    assert "Wrong username or password." in page
    assert 'value="ann"' in page
    assert 'value="wrong-pass"' not in page


def test_goodbye_page_does_not_frame_a_missed_day_as_a_loss(user):
    page = user.post("/logout", follow_redirects=True).get_data(as_text=True)
    assert "Don't break it" not in page
