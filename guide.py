"""Zeus, the welcome guide.

A short, skippable walk-through shown after sign-up (and from the profile page)
that helps a new user create a first goal, intention and habit. The habit step
uses an "After I ___, I will ___" plan, based on implementation intentions
(Gollwitzer, 1999).
"""
from datetime import date, timedelta

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from auth import login_required
from db import execute, query

bp = Blueprint("guide", __name__, url_prefix="/welcome")

STEPS = ["intro", "goal", "intention", "habit", "done"]


def guide_goal():
    """The goal made in this guide, if it still exists and belongs to this user."""
    goal_id = session.get("guide_goal")
    if goal_id is None:
        return None
    return query("SELECT id, title FROM goals WHERE id = %s AND user_id = %s",
                 (goal_id, g.user["id"]), one=True)


def step_page(step, **context):
    return render_template(f"guide/{step}.html", step=STEPS.index(step),
                           total=len(STEPS) - 1, goal=guide_goal(), **context)


@bp.route("/")
@login_required
def intro():
    session.pop("guide_goal", None)
    return step_page("intro")


@bp.route("/goal", methods=["GET", "POST"])
@login_required
def goal():
    if request.method == "POST":
        title = request.form["title"].strip()
        target_date = request.form["target_date"] or None
        if not title:
            flash("Give your goal a name, or skip this step.")
            return step_page("goal")
        execute("INSERT INTO goals (user_id, title, description, target_date) "
                "VALUES (%s, %s, '', %s)", (g.user["id"], title, target_date))
        created = query("SELECT id FROM goals WHERE user_id = %s ORDER BY id DESC LIMIT 1",
                        (g.user["id"],), one=True)
        session["guide_goal"] = created["id"]
        return redirect(url_for("guide.intention"))
    return step_page("goal")


@bp.route("/intention", methods=["GET", "POST"])
@login_required
def intention():
    current_goal = guide_goal()
    if current_goal is None:
        # Every intention needs a goal, so without one this step is skipped.
        return redirect(url_for("guide.habit"))
    if request.method == "POST":
        title = request.form["title"].strip()
        due_date = request.form["due_date"]
        if not title or not due_date:
            flash("Give the step a name and a date, or skip this step.")
            return step_page("intention")
        execute("INSERT INTO intentions (user_id, goal_id, title, due_date) "
                "VALUES (%s, %s, %s, %s)", (g.user["id"], current_goal["id"], title, due_date))
        return redirect(url_for("guide.habit"))
    return step_page("intention", tomorrow=date.today() + timedelta(days=1))


@bp.route("/habit", methods=["GET", "POST"])
@login_required
def habit():
    if request.method == "POST":
        cue = request.form["cue"].strip()
        title = request.form["title"].strip()
        time_of_day = request.form["time_of_day"] or "08:00"
        if not title:
            flash("Say what you will do, or skip this step.")
            return step_page("habit")
        current_goal = guide_goal()
        execute("INSERT INTO habits (user_id, goal_id, title, cue, frequency, time_of_day) "
                "VALUES (%s, %s, %s, %s, 'daily', %s)",
                (g.user["id"], current_goal["id"] if current_goal else None,
                 title, f"After I {cue}" if cue else None, time_of_day))
        return redirect(url_for("guide.done"))
    return step_page("habit")


@bp.route("/done")
@login_required
def done():
    page = step_page("done")
    session.pop("guide_goal", None)
    return page
