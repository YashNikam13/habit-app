from datetime import date, timedelta

from db import execute
from test_features import add_habit

TODAY = date.today()


def tick(app, habit_id, *days_ago):
    with app.app_context():
        for n in days_ago:
            execute("INSERT INTO habit_completions (habit_id, done_on) VALUES (%s, %s)",
                    (habit_id, TODAY - timedelta(days=n)))


def test_streaks_page_needs_login(client):
    assert client.get("/stats/").status_code == 302


def test_no_habits_shows_zeus(user):
    page = user.get("/stats/").get_data(as_text=True)
    assert "Every day you show up counts." in page
    assert "No habits yet, so there's no chain to keep." in page


def test_stats_count_streaks_rate_and_completions(app, user):
    add_habit(user, title="Stretch", cue="", goal_id="")
    # Done 5 of the last 6 days (missed 3 days ago), not yet today.
    tick(app, 1, 1, 2, 4, 5, 6)
    page = user.get("/stats/").get_data(as_text=True)
    assert "<strong>2</strong><span>Current streak" in page
    assert "<strong>3</strong><span>Best streak" in page
    # 6 days due (today doesn't count until it's done), 5 done.
    assert "<strong>83.3%</strong><span>All time" in page
    assert "<strong>5</strong><span>Completions" in page
    assert 'class="rate-line"' in page and 'class="heatmap"' in page


def test_one_habit_can_be_picked(app, user):
    add_habit(user, title="Stretch", cue="", goal_id="")
    add_habit(user, title="Read", cue="", goal_id="")
    tick(app, 1, 1, 2)
    page = user.get("/stats/?habit=2").get_data(as_text=True)
    assert "<strong>0</strong><span>Completions" in page
    assert "Tick this habit off on the Today page" in page
    assert user.get("/stats/?habit=1").get_data(as_text=True).count("<strong>2</strong>") == 3


def test_someone_elses_habit_is_not_found(app, user, client):
    add_habit(user, title="Stretch", cue="", goal_id="")
    user.post("/logout")
    from conftest import sign_up
    sign_up(client, username="bob")
    assert client.get("/stats/?habit=1").status_code == 404


def test_weekday_bars_and_heatmap_levels(app, user):
    from stats import heatmap, weekday_bars
    habit = {"id": 1, "frequency": "daily", "day_of_week": None}
    monday = TODAY - timedelta(days=TODAY.weekday() + 7)
    done = {1: {monday, monday + timedelta(days=1), monday - timedelta(days=7)}}
    bars = weekday_bars([habit], done)
    assert [b["count"] for b in bars] == [2, 1, 0, 0, 0, 0, 0]
    cells = {cell["day"]: cell for week in heatmap([habit], done, TODAY) for cell in week}
    assert cells[monday]["level"] == 4
    assert cells[monday + timedelta(days=2)]["level"] == 0


DAILY = {"id": 1, "title": "Stretch", "frequency": "daily", "day_of_week": None}


def test_badges_unlock_at_each_milestone():
    from stats import badges
    earned = badges(7)
    assert [b["name"] for b in earned if b["earned"]] == ["Spark", "Thunderclap"]
    assert earned[2]["left"] == 7


def test_week_compare_and_habit_rows():
    from stats import habit_rows, week_compare
    monday = TODAY - timedelta(days=TODAY.weekday())
    last_week = {monday - timedelta(days=n) for n in range(1, 8)}
    done = {1: last_week | {monday - timedelta(days=14)}}
    compare = week_compare([DAILY], done, TODAY)
    assert compare["before"] == 100
    row = habit_rows([DAILY], done, TODAY)[0]
    assert len(row["recent"]) == 14
    assert row["recent"][-1]["state"] == "today"
    assert row["recent"][-2]["state"] == ("done" if TODAY.weekday() == 0 else "missed")


def test_bolts_by_week_counts_habit_ticks():
    from stats import BOLT_WEEKS, bolts_by_week
    monday = TODAY - timedelta(days=TODAY.weekday())
    done = {1: {monday - timedelta(days=7), monday - timedelta(days=6)}}
    weeks = bolts_by_week([DAILY], done, TODAY)
    assert len(weeks) == BOLT_WEEKS
    assert weeks[-2]["bolts"] == 10 and weeks[-2]["h"] == 100
    assert weeks[-1]["bolts"] == 0


def test_insights_name_the_strongest_day_and_best_habit():
    from stats import habit_rows, insights, week_compare
    other = dict(DAILY, id=2, title="Read")
    start = TODAY - timedelta(days=56)
    # Stretch is done every day except Saturdays; Read only on Mondays.
    stretch = {start + timedelta(days=n) for n in range(56)
               if (start + timedelta(days=n)).weekday() != 5}
    read = {day for day in stretch if day.weekday() == 0}
    done = {1: stretch, 2: read}
    habits = [DAILY, other]
    rows = habit_rows(habits, done, TODAY)
    notes = [text for _, text in insights(habits, done, TODAY, rows,
                                          week_compare(habits, done, TODAY))]
    assert any(text.startswith("You're strongest on Mondays") and "Saturdays hardest" in text
               for text in notes)
    assert any("most consistent habit is “Stretch”" in text for text in notes)


def test_streaks_page_shows_every_section(app, user):
    add_habit(user, title="Stretch", cue="", goal_id="")
    tick(app, 1, 1, 2, 3)
    page = user.get("/stats/").get_data(as_text=True)
    for section in ["This week vs last", "Zeus noticed", "Bolts from habits",
                    "Every habit", "Milestones", 'class="badge earned"']:
        assert section in page


def test_streaks_page_does_not_frame_a_missed_day_as_a_loss(user):
    add_habit(user, goal_id="")
    page = user.get("/stats/").get_data(as_text=True)
    assert "Don't break the chain" not in page
    assert "best streak, badges and bolts" in page
