"""`flask seed-demo`: a demo account full of realistic data, for screenshots and demos.

It creates (or re-creates) one account with about three months of history:
goals at different stages, intentions done and due, habits with a mix of
strong and patchy streaks, and a few Zeus outfits bought with the bolts earned.
Only that one account is touched; nothing else in the database changes.
"""
import random
from datetime import date, time, timedelta

import click
from flask.cli import with_appcontext

from auth import ph
from db import execute, get_db
from zeus import CATALOGUE, wallet

DAYS_OF_HISTORY = 90

# (title, why, target in days from today or None, [(intention, due in days, done)])
GOALS = [
    ("Run a half marathon", "Feel fit and strong, and prove to myself I can do it.", 60, [
        ("Buy proper running shoes", -42, True),
        ("Download a 12-week training plan", -38, True),
        ("Run 5 km without stopping", -15, True),
        ("Run 10 km", 9, False),
        ("Book a place in the race", 24, False),
    ]),
    ("Finish my MSc dissertation", "Graduate with a project I'm proud of.", 95, [
        ("Agree the topic with my supervisor", -70, True),
        ("Write the literature review", -20, True),
        ("Build the first working version", -6, True),
        ("Write the evaluation chapter", 0, False),
        ("Send the full draft to my supervisor", 45, False),
    ]),
    ("Learn Spanish basics", "Hold a simple conversation on my summer trip.", 5, [
        ("Finish unit 1 on Duolingo", -30, True),
        ("Learn 100 common words", -3, False),
    ]),
    ("Build a reading habit", "Spend less time on my phone and more on stories.", None, [
        ("Choose my first 3 books", -60, True),
        ("Finish 'Atomic Habits'", -12, True),
    ]),
]

# (title, cue, goal index or None, frequency, weekday for weekly, time,
#  chance done on a day, length of the current unbroken run)
HABITS = [
    ("Stretch for 5 minutes", "After I wake up", 0, "daily", None, time(7, 0), 0.9, 21),
    ("Long run", None, 0, "weekly", 5, time(8, 30), 0.85, 6),
    ("Write 300 words", "After I make my morning coffee", 1, "daily", None, time(9, 30), 0.72, 3),
    ("Drink a glass of water", "After I sit down at my desk", None, "daily", None, time(10, 0), 0.84, 9),
    ("Practise Spanish for 10 minutes", "After lunch", 2, "daily", None, time(13, 0), 0.62, 0),
    ("Read 10 pages", "After dinner", 3, "daily", None, time(21, 0), 0.78, 5),
]
# Ticked off already today, so the Today page shows a day in progress.
DONE_TODAY = {"Stretch for 5 minutes", "Drink a glass of water"}

OUTFIT = ["robe-purple", "head-crown", "bolt-blue", "aura-clouds", "extra-eagle"]


def insert(sql, params):
    """Run an INSERT ... RETURNING id and commit it."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        new_id = cur.fetchone()["id"]
    conn.commit()
    return new_id


def history(chance, run, rng, days, weekday=None):
    """Days in the past when a habit was done. Weekends are a little harder.
    The last `run` due days are all done and the one before is missed, so the
    habit has a current streak of exactly that length."""
    today = date.today()
    done = set()
    due_count = 0
    for n in range(1, days + 1):
        day = today - timedelta(days=n)
        if weekday is not None and day.weekday() != weekday:
            continue
        due_count += 1
        if due_count <= run:
            done.add(day)
        elif due_count == run + 1:
            continue  # the day the current streak started after
        elif rng.random() < chance - (0.12 if day.weekday() >= 5 and weekday is None else 0):
            done.add(day)
    return done


@click.command("seed-demo")
@click.option("--username", default="alex", show_default=True)
@click.option("--full-name", default=None, help="Name shown on the profile (default: the username).")
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True,
              help="Password for the demo account.")
@with_appcontext
def seed_demo(username, full_name, password):
    """Create a demo account with three months of realistic data."""
    if len(password) < 8:
        raise click.BadParameter("use at least 8 characters", param_hint="--password")
    rng = random.Random(7)  # same data every time
    today = date.today()
    execute("DELETE FROM users WHERE username = %s", (username,))
    user_id = insert("INSERT INTO users (username, email, full_name, password_hash) "
                     "VALUES (%s, %s, %s, %s) RETURNING id",
                     (username, f"{username}@demo.invalid", full_name or username.title(),
                      ph.hash(password)))

    goal_ids = []
    for title, why, target, intentions in GOALS:
        target_date = today + timedelta(days=target) if target is not None else None
        goal_id = insert("INSERT INTO goals (user_id, title, description, target_date) "
                         "VALUES (%s, %s, %s, %s) RETURNING id",
                         (user_id, title, why, target_date))
        goal_ids.append(goal_id)
        for step, due, done in intentions:
            execute("INSERT INTO intentions (user_id, goal_id, title, due_date, due_time, done) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (user_id, goal_id, step, today + timedelta(days=due),
                     time(14, 0) if due == 0 else None, done))

    for title, cue, goal, frequency, weekday, at, chance, run in HABITS:
        habit_id = insert("INSERT INTO habits (user_id, goal_id, title, cue, frequency, "
                          "day_of_week, time_of_day) VALUES (%s, %s, %s, %s, %s, %s, %s) "
                          "RETURNING id",
                          (user_id, goal_ids[goal] if goal is not None else None, title, cue,
                           frequency, weekday, at))
        days = history(chance, run, rng, DAYS_OF_HISTORY, weekday)
        if title in DONE_TODAY:
            days.add(today)
        for day in sorted(days):
            execute("INSERT INTO habit_completions (habit_id, done_on) VALUES (%s, %s)",
                    (habit_id, day))

    balance = wallet(user_id)["balance"]
    for key in OUTFIT:
        item = CATALOGUE[key]
        if item["price"] > balance:
            continue
        balance -= item["price"]
        execute("INSERT INTO zeus_owned (user_id, item_key, price_paid) VALUES (%s, %s, %s)",
                (user_id, key, item["price"]))
        execute("INSERT INTO zeus_outfit (user_id, slot, item_key) VALUES (%s, %s, %s) "
                "ON CONFLICT (user_id, slot) DO UPDATE SET item_key = EXCLUDED.item_key",
                (user_id, item["slot"], key))

    click.echo(f"Demo account '{username}' is ready with {len(GOALS)} goals, "
               f"{len(HABITS)} habits and {DAYS_OF_HISTORY} days of history "
               f"({wallet(user_id)['balance']} bolts left to spend).")


def init_app(app):
    app.cli.add_command(seed_demo)
