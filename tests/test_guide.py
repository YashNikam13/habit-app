from datetime import date, timedelta

from conftest import sign_up

TOMORROW = (date.today() + timedelta(days=1)).isoformat()


def test_sign_up_starts_the_guide(client):
    response = sign_up(client)
    assert response.request.path == "/welcome/"
    assert b"I'm <strong>Zeus</strong>" in response.data


def test_guide_creates_a_goal_intention_and_if_then_habit(user, db):
    user.get("/welcome/")
    response = user.post("/welcome/goal", data={"title": "Run 5 km", "target_date": ""},
                         follow_redirects=True)
    assert response.request.path == "/welcome/intention"
    user.post("/welcome/intention", data={"title": "Find a route", "due_date": TOMORROW})
    response = user.post("/welcome/habit", data={"cue": "have breakfast", "title": "Go for a run",
                                                 "time_of_day": "07:30"},
                         follow_redirects=True)
    assert b"You're all set!" in response.data

    goal = db("SELECT * FROM goals", one=True)
    intention = db("SELECT * FROM intentions", one=True)
    habit = db("SELECT * FROM habits", one=True)
    assert goal["title"] == "Run 5 km"
    assert (intention["title"], intention["goal_id"]) == ("Find a route", goal["id"])
    assert (habit["title"], habit["cue"], habit["goal_id"]) == \
        ("Go for a run", "After I have breakfast", goal["id"])
    assert habit["frequency"] == "daily"


def test_skipping_the_goal_also_skips_the_intention_step(user, db):
    user.get("/welcome/")
    response = user.get("/welcome/intention", follow_redirects=True)
    assert response.request.path == "/welcome/habit"
    user.post("/welcome/habit", data={"cue": "", "title": "Drink water", "time_of_day": ""})
    habit = db("SELECT * FROM habits", one=True)
    assert (habit["cue"], habit["goal_id"]) == (None, None)
    assert db("SELECT * FROM goals") == []


def test_blank_answers_are_not_saved(user, db):
    user.post("/welcome/goal", data={"title": "  ", "target_date": ""})
    user.post("/welcome/habit", data={"cue": "wake up", "title": " ", "time_of_day": ""})
    assert db("SELECT * FROM goals") == []
    assert db("SELECT * FROM habits") == []


def test_guide_needs_you_to_be_logged_in(client):
    for page in ["/welcome/", "/welcome/goal", "/welcome/intention", "/welcome/habit",
                 "/welcome/done"]:
        assert client.get(page).status_code == 302


def test_guide_can_be_replayed_from_the_profile(user):
    assert b'href="/welcome/"' in user.get("/profile").data
