from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import login_required
from db import execute, query
from goals import owned_goal_id

bp = Blueprint("habits", __name__, url_prefix="/habits")

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def get_habit(habit_id):
    habit = query("SELECT * FROM habits WHERE id = %s AND user_id = %s",
                  (habit_id, g.user["id"]), one=True)
    if habit is None:
        abort(404)
    return habit


def read_form():
    title = request.form["title"].strip()
    cue = request.form["cue"].strip() or None
    frequency = request.form["frequency"]
    time_of_day = request.form["time_of_day"]
    goal_id = owned_goal_id(request.form["goal_id"])
    day_of_week = request.form["day_of_week"] if frequency == "weekly" else None
    return title, cue, frequency, day_of_week, time_of_day, goal_id


def user_goals():
    return query("SELECT id, title FROM goals WHERE user_id = %s ORDER BY title",
                 (g.user["id"],))


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        title, cue, frequency, day_of_week, time_of_day, goal_id = read_form()
        if not title:
            flash("Please give the habit a name.")
            return render_template("habits/form.html", habit=None, goals=user_goals(), days=DAYS)
        execute("INSERT INTO habits (user_id, title, cue, frequency, day_of_week, time_of_day, goal_id) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (g.user["id"], title, cue, frequency, day_of_week, time_of_day, goal_id))
        flash("Habit added.")
        return redirect(url_for("today.index"))
    return render_template("habits/form.html", habit=None, goals=user_goals(), days=DAYS)


@bp.route("/<int:habit_id>/edit", methods=["GET", "POST"])
@login_required
def edit(habit_id):
    habit = get_habit(habit_id)
    if request.method == "POST":
        title, cue, frequency, day_of_week, time_of_day, goal_id = read_form()
        if not title:
            flash("Please give the habit a name.")
            return render_template("habits/form.html", habit=habit, goals=user_goals(), days=DAYS)
        execute("UPDATE habits SET title = %s, cue = %s, frequency = %s, day_of_week = %s, "
                "time_of_day = %s, goal_id = %s WHERE id = %s",
                (title, cue, frequency, day_of_week, time_of_day, goal_id, habit_id))
        flash("Habit saved.")
        return redirect(url_for("today.index"))
    return render_template("habits/form.html", habit=habit, goals=user_goals(), days=DAYS)


@bp.route("/<int:habit_id>/delete", methods=["POST"])
@login_required
def delete(habit_id):
    get_habit(habit_id)
    execute("DELETE FROM habits WHERE id = %s", (habit_id,))
    flash("Habit deleted.")
    return redirect(url_for("today.index"))