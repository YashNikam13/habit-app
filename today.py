from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, url_for

from auth import login_required
from db import execute, query
from habits import DAYS
from zeus import HABIT_BOLTS, INTENTION_BOLTS

bp = Blueprint("today", __name__, url_prefix="/today")


def is_due(habit, day):
    if habit["frequency"] == "daily":
        return True
    return day.weekday() == habit["day_of_week"]


def streak(habit, done_days, day):
    step = timedelta(days=1 if habit["frequency"] == "daily" else 7)
    if habit["frequency"] == "weekly":
        day = day - timedelta(days=(day.weekday() - habit["day_of_week"]) % 7)
    if day not in done_days:
        day = day - step
    count = 0
    while day in done_days:
        count += 1
        day = day - step
    return count


def best_streak(habit, done_days):
    step = timedelta(days=1 if habit["frequency"] == "daily" else 7)
    best = 0
    for day in done_days:
        if day - step not in done_days:
            length = 0
            while day in done_days:
                length += 1
                day = day + step
            best = max(best, length)
    return best


def completion_rate(habit, done_days, today):
    if not done_days:
        return 0
    day = max(min(done_days), today - timedelta(days=29))
    due = 0
    done = 0
    while day <= today:
        if is_due(habit, day) and (day < today or day in done_days):
            due += 1
            if day in done_days:
                done += 1
        day = day + timedelta(days=1)
    return round(done / due * 100) if due else 0

@bp.route("/")
@login_required
def index():
    now = datetime.now()
    today = now.date()
    tasks = []

    habits = query("SELECT * FROM habits WHERE user_id = %s", (g.user["id"],))
    for habit in habits:
        rows = query("SELECT done_on FROM habit_completions WHERE habit_id = %s", (habit["id"],))
        done_days = {row["done_on"] for row in rows}
        habit["streak"] = streak(habit, done_days, today)
        habit["best"] = best_streak(habit, done_days)
        habit["rate"] = completion_rate(habit, done_days, today)
        if is_due(habit, today):
            tasks.append({"kind": "habit", "id": habit["id"], "title": habit["title"],
                          "time": habit["time_of_day"], "done": today in done_days,
                          "streak": habit["streak"], "cue": habit["cue"]})

    intentions = query("SELECT * FROM intentions WHERE user_id = %s ORDER BY due_date, due_time",
                       (g.user["id"],))
    overdue = []
    for intention in intentions:
        if intention["due_date"] == today:
            tasks.append({"kind": "intention", "id": intention["id"], "title": intention["title"],
                          "time": intention["due_time"], "done": intention["done"]})
        elif intention["due_date"] < today and not intention["done"]:
            overdue.append(intention)

    tasks.sort(key=lambda task: task["time"] or datetime.max.time())

    next_task = None
    for task in tasks:
        if not task["done"] and (task["time"] is None or task["time"] >= now.time()):
            next_task = task
            break
    if next_task is None:
        for task in tasks:
            if not task["done"]:
                next_task = task
                break

    return render_template("today.html", tasks=tasks, next_task=next_task, overdue=overdue,
                           habits=habits, intentions=intentions, today=today, days=DAYS)


@bp.route("/habit/<int:habit_id>/done", methods=["POST"])
@login_required
def toggle_habit(habit_id):
    habit = query("SELECT id FROM habits WHERE id = %s AND user_id = %s",
                  (habit_id, g.user["id"]), one=True)
    if habit is None:
        abort(404)
    today = date.today()
    if query("SELECT 1 FROM habit_completions WHERE habit_id = %s AND done_on = %s",
             (habit_id, today), one=True):
        execute("DELETE FROM habit_completions WHERE habit_id = %s AND done_on = %s",
                (habit_id, today))
        flash(f"Unticked: −{HABIT_BOLTS} ⚡ bolts")
    else:
        execute("INSERT INTO habit_completions (habit_id, done_on) VALUES (%s, %s)",
                (habit_id, today))
        flash(f"+{HABIT_BOLTS} ⚡ bolts earned!")
    return redirect(url_for("today.index"))


@bp.route("/intention/<int:intention_id>/done", methods=["POST"])
@login_required
def toggle_intention(intention_id):
    intention = query("SELECT id, done FROM intentions WHERE id = %s AND user_id = %s",
                      (intention_id, g.user["id"]), one=True)
    if intention is None:
        abort(404)
    execute("UPDATE intentions SET done = NOT done WHERE id = %s", (intention_id,))
    if intention["done"]:
        flash(f"Unticked: −{INTENTION_BOLTS} ⚡ bolts")
    else:
        flash(f"+{INTENTION_BOLTS} ⚡ bolts earned!")
    return redirect(url_for("today.index"))