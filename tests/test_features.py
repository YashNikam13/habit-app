from datetime import date, timedelta

from conftest import sign_up


def add_goal(client, title="Run a half marathon"):
    client.post("/goals/new", data={"title": title, "description": "", "target_date": ""})


def add_habit(client, title="Morning run", cue="After breakfast", goal_id="1"):
    client.post("/habits/new", data={"title": title, "cue": cue, "frequency": "daily",
                                     "day_of_week": "0", "time_of_day": "07:00",
                                     "goal_id": goal_id})


def add_intention(client, title="Buy shoes", due=None):
    due = due or date.today()
    client.post("/intentions/new", data={"title": title, "goal_id": "1",
                                         "due_date": due.isoformat(), "due_time": ""})


def test_goal_appears_on_goals_page(user):
    add_goal(user)
    response = user.get("/goals/")
    assert b"Run a half marathon" in response.data


def test_intention_needs_a_goal_first(user):
    response = user.get("/intentions/new", follow_redirects=True)
    assert b"Add a goal first" in response.data


def test_habit_is_due_today_with_its_cue(user):
    add_goal(user)
    add_habit(user)
    response = user.get("/today/")
    assert b"Morning run" in response.data
    assert b"After breakfast" in response.data


def test_ticking_a_habit_records_it_and_starts_a_streak(user, db):
    add_goal(user)
    add_habit(user)
    user.post("/today/habit/1/done")
    assert db("SELECT done_on FROM habit_completions")[0]["done_on"] == date.today()
    assert b"1 in a row" in user.get("/today/").data


def test_ticking_twice_undoes_it(user, db):
    add_goal(user)
    add_habit(user)
    user.post("/today/habit/1/done")
    user.post("/today/habit/1/done")
    assert db("SELECT * FROM habit_completions") == []


def test_overdue_intention_is_shown(user):
    add_goal(user)
    add_intention(user, "Buy shoes", date.today() - timedelta(days=2))
    response = user.get("/today/")
    assert b"Overdue" in response.data
    assert b"Buy shoes" in response.data


def test_goal_shows_progress(user):
    add_goal(user)
    add_intention(user, "Buy shoes")
    add_intention(user, "Book a race")
    user.post("/today/intention/1/done")
    response = user.get("/goals/")
    assert b"1 of 2 intentions done" in response.data


def test_deleting_a_goal_deletes_its_intentions(user, db):
    add_goal(user)
    add_intention(user)
    user.post("/goals/1/delete")
    assert db("SELECT * FROM intentions") == []


def test_other_users_cannot_see_or_change_your_goals(user):
    add_goal(user)
    user.post("/logout")
    sign_up(user, username="bob")
    assert user.get("/goals/1/edit").status_code == 404
    assert user.post("/goals/1/delete").status_code == 404
    assert b"Run a half marathon" not in user.get("/goals/").data


def test_cannot_link_a_habit_to_someone_elses_goal(user, db):
    add_goal(user)
    user.post("/logout")
    sign_up(user, username="bob")
    response = user.post("/habits/new", data={"title": "Sneaky", "cue": "", "frequency": "daily",
                                              "day_of_week": "0", "time_of_day": "07:00",
                                              "goal_id": "1"})
    assert response.status_code == 404
    assert db("SELECT * FROM habits") == []


def test_cannot_add_an_intention_to_someone_elses_goal(user, db):
    add_goal(user)
    user.post("/logout")
    sign_up(user, username="bob")
    add_goal(user, title="Bob's goal")
    response = user.post("/intentions/new", data={"title": "Sneaky", "goal_id": "1",
                                                  "due_date": date.today().isoformat(),
                                                  "due_time": ""})
    assert response.status_code == 404
    assert db("SELECT * FROM intentions") == []


def test_blank_titles_are_rejected(user, db):
    add_goal(user, title="   ")
    assert db("SELECT * FROM goals") == []
    add_goal(user)
    add_habit(user, title="  ")
    add_intention(user, title="  ")
    assert db("SELECT * FROM habits") == []
    assert db("SELECT * FROM intentions") == []


def test_climber_starts_at_the_foot_and_ends_at_the_summit():
    from goals import TRAIL, trail_point
    assert trail_point(0) == TRAIL[0]
    assert trail_point(100) == TRAIL[-1]
    x, y = trail_point(50)
    assert TRAIL[-1][1] < y < TRAIL[0][1]


def test_goal_card_shows_days_left_and_next_step(user):
    target = date.today() + timedelta(days=10)
    user.post("/goals/new", data={"title": "Run a half marathon", "description": "",
                                  "target_date": target.isoformat()})
    add_intention(user, "Buy shoes")
    add_intention(user, "Book a race", due=date.today() + timedelta(days=3))
    user.post("/today/intention/1/done")
    page = user.get("/goals/").get_data(as_text=True)
    assert "10 days left" in page
    assert "Book a race" in page and "Next step:" in page
    assert "50%" in page


def test_finished_goal_reaches_the_summit(user):
    add_goal(user)
    add_intention(user, "Buy shoes")
    user.post("/today/intention/1/done")
    page = user.get("/goals/").get_data(as_text=True)
    assert "100%" in page
    assert 'class="climber"' not in page
    assert "summit-flag reached" in page


def test_today_groups_tasks_by_part_of_the_day():
    from datetime import time
    from today import day_part, group_by_part
    assert [day_part(t) for t in (time(7), time(12), time(16, 59), time(17), None)] == \
        ["Morning", "Afternoon", "Afternoon", "Evening", "Any time"]
    tasks = [{"time": time(21)}, {"time": None}, {"time": time(8)}]
    assert [name for name, _, _ in group_by_part(tasks)] == ["Morning", "Evening", "Any time"]


def test_zeus_message_follows_progress():
    from datetime import datetime
    from today import zeus_message
    morning = datetime(2026, 12, 1, 8, 0)
    first = {"title": "Stretch", "done": False}
    assert zeus_message(morning, [], None).startswith("Good morning! Nothing is planned")
    assert "start with “Stretch”" in zeus_message(morning, [first], first)
    assert "1 down, 1 to go" in zeus_message(morning, [dict(first, done=True), first], first)
    assert "Everything is done" in zeus_message(morning, [dict(first, done=True)], None)


def test_today_page_shows_ring_and_up_next(user):
    add_goal(user)
    add_intention(user, "Buy shoes")
    page = user.get("/today/").get_data(as_text=True)
    assert "0/1" in page and "Up next" in page and "+10 ⚡" in page
    user.post("/today/intention/1/done")
    page = user.get("/today/").get_data(as_text=True)
    assert "1/1" in page and "bolt-burst" in page


def test_new_goal_form_offers_ideas_and_a_preview(user):
    page = user.get("/goals/new").get_data(as_text=True)
    assert 'class="idea-chip" data-title="Run a half marathon"' in page
    assert 'id="preview-title"' in page and "goal-mountain" in page
    assert 'data-months="3"' in page


def test_edit_goal_form_shows_the_goal_without_ideas(user):
    add_goal(user)
    page = user.get("/goals/1/edit").get_data(as_text=True)
    assert "Edit goal" in page and "Save changes" in page
    assert 'value="Run a half marathon"' in page
    assert "idea-chip" not in page


def test_nav_highlights_the_current_page(user):
    page = user.get("/goals/").get_data(as_text=True)
    assert 'class="nav-link on" aria-current="page">' in page.replace("  ", " ") or \
        'nav-link on' in page
    assert page.count("nav-link on") == 1
    assert 'href="/goals/" class="nav-link on"' in page
    assert "nav-avatar" in page and "nav-bolts" in page


def test_logged_out_nav_shows_log_in_and_sign_up(client):
    page = client.get("/").get_data(as_text=True)
    assert "nav-pill" in page and "nav-main" not in page


# Tests added after the requirements traceability check found these features untested.

def test_editing_your_details_saves_them(user, db):
    response = user.post("/profile", data={"email": "Ann.New@Example.com", "full_name": "Ann Lee",
                                           "new_password": ""}, follow_redirects=True)
    assert b"Your details have been saved." in response.data
    row = db("SELECT email, full_name FROM users WHERE username = 'ann'", one=True)
    assert (row["email"], row["full_name"]) == ("ann.new@example.com", "Ann Lee")


def test_editing_details_rejects_an_email_already_used(user, db):
    user.post("/logout")
    sign_up(user, username="bob")
    response = user.post("/profile", data={"email": "ann@example.com", "full_name": "",
                                           "new_password": ""}, follow_redirects=True)
    assert b"That email is used by another account." in response.data
    assert db("SELECT email FROM users WHERE username = 'bob'", one=True)["email"] == "bob@example.com"


def test_editing_a_goal_saves_it(user, db):
    add_goal(user)
    user.post("/goals/1/edit", data={"title": "Run a full marathon", "description": "Next year",
                                     "target_date": ""})
    row = db("SELECT title, description FROM goals WHERE id = 1", one=True)
    assert (row["title"], row["description"]) == ("Run a full marathon", "Next year")


def test_editing_a_habit_saves_it(user, db):
    add_habit(user, title="Stretch", cue="After I wake up", goal_id="")
    user.post("/habits/1/edit", data={"title": "Long run", "cue": "", "frequency": "weekly",
                                      "day_of_week": "5", "time_of_day": "08:30", "goal_id": ""})
    row = db("SELECT title, cue, frequency, day_of_week FROM habits WHERE id = 1", one=True)
    assert (row["title"], row["cue"], row["frequency"], row["day_of_week"]) == \
        ("Long run", None, "weekly", 5)


def test_deleting_a_habit_removes_it_and_its_history(user, db):
    add_habit(user, title="Stretch", cue="", goal_id="")
    user.post("/today/habit/1/done")
    user.post("/habits/1/delete")
    assert db("SELECT count(*) AS n FROM habits", one=True)["n"] == 0
    assert db("SELECT count(*) AS n FROM habit_completions", one=True)["n"] == 0


def test_other_users_cannot_edit_or_delete_your_habit(user, db):
    add_habit(user, title="Stretch", cue="", goal_id="")
    user.post("/logout")
    sign_up(user, username="bob")
    assert user.get("/habits/1/edit").status_code == 404
    assert user.post("/habits/1/delete").status_code == 404
    assert db("SELECT title FROM habits WHERE id = 1", one=True)["title"] == "Stretch"


def test_editing_an_intention_saves_it(user, db):
    add_goal(user)
    add_intention(user, "Buy shoes")
    later = date.today() + timedelta(days=7)
    user.post("/intentions/1/edit", data={"title": "Buy trail shoes", "goal_id": "1",
                                          "due_date": later.isoformat(), "due_time": "18:00"})
    row = db("SELECT title, due_date FROM intentions WHERE id = 1", one=True)
    assert (row["title"], row["due_date"]) == ("Buy trail shoes", later)


def test_deleting_an_intention_removes_it(user, db):
    add_goal(user)
    add_intention(user, "Buy shoes")
    user.post("/intentions/1/delete")
    assert db("SELECT count(*) AS n FROM intentions", one=True)["n"] == 0


def test_other_users_cannot_edit_or_delete_your_intention(user, db):
    add_goal(user)
    add_intention(user, "Buy shoes")
    user.post("/logout")
    sign_up(user, username="bob")
    assert user.get("/intentions/1/edit").status_code == 404
    assert user.post("/intentions/1/delete").status_code == 404
    assert db("SELECT title FROM intentions WHERE id = 1", one=True)["title"] == "Buy shoes"


def test_goal_form_keeps_what_was_typed_after_an_error(user):
    page = user.post("/goals/new", data={"title": " ", "description": "Feel fitter",
                                         "target_date": ""}).get_data(as_text=True)
    assert "Please give the goal a title." in page
    assert "Feel fitter</textarea>" in page


def test_goal_card_links_to_add_a_step_and_a_habit_for_that_goal(user):
    add_goal(user)
    add_intention(user)
    page = user.get("/goals/").get_data(as_text=True)
    assert "/intentions/new?goal_id=1" in page and "/habits/new?goal_id=1" in page
    assert 'value="1" selected' in user.get("/intentions/new?goal_id=1").get_data(as_text=True)
    assert 'value="1" selected' in user.get("/habits/new?goal_id=1").get_data(as_text=True)


def test_habit_form_hides_the_day_for_daily_habits_and_has_cancel(user):
    page = user.get("/habits/new").get_data(as_text=True)
    assert 'id="habit-day" hidden' in page
    assert ">Cancel</a>" in page
    assert ">Cancel</a>" in user.get("/intentions/new", follow_redirects=True).get_data(as_text=True)
