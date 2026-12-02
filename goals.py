from datetime import date
from math import dist

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import login_required
from db import execute, query

bp = Blueprint("goals", __name__, url_prefix="/goals")

# The zig-zag trail up the mountain drawn for each goal (in the SVG's 160x100
# coordinates), from the foot of the mountain to the summit flag.
TRAIL = [(30, 92), (100, 80), (56, 64), (98, 50), (70, 38), (80, 22)]


def trail_point(percent):
    """Where the climber stands on TRAIL after `percent` of the intentions are done."""
    legs = list(zip(TRAIL, TRAIL[1:]))
    remaining = sum(dist(a, b) for a, b in legs) * percent / 100
    for a, b in legs:
        length = dist(a, b)
        if remaining <= length:
            t = remaining / length
            return round(a[0] + (b[0] - a[0]) * t, 1), round(a[1] + (b[1] - a[1]) * t, 1)
        remaining -= length
    return TRAIL[-1]


def get_goal(goal_id):
    goal = query("SELECT * FROM goals WHERE id = %s AND user_id = %s",
                 (goal_id, g.user["id"]), one=True)
    if goal is None:
        abort(404)
    return goal


def owned_goal_id(goal_id):
    """Return goal_id as an int if it is one of the current user's goals.

    An empty value means "no goal" and returns None. Anything else aborts,
    so a user cannot attach their habits or intentions to someone else's goal.
    """
    if not goal_id:
        return None
    try:
        goal_id = int(goal_id)
    except ValueError:
        abort(400)
    get_goal(goal_id)
    return goal_id


@bp.route("/")
@login_required
def index():
    goals = query("SELECT * FROM goals WHERE user_id = %s ORDER BY target_date",
                  (g.user["id"],))
    for goal in goals:
        goal["habits"] = query("SELECT title, frequency FROM habits "
                               "WHERE goal_id = %s AND user_id = %s ORDER BY title",
                               (goal["id"], g.user["id"]))
        goal["intentions"] = query("SELECT title, due_date, done FROM intentions "
                                   "WHERE goal_id = %s AND user_id = %s ORDER BY due_date",
                                   (goal["id"], g.user["id"]))
        total = len(goal["intentions"])
        goal["done_count"] = sum(1 for intention in goal["intentions"] if intention["done"])
        goal["percent"] = round(goal["done_count"] / total * 100) if total else 0
        goal["climber"] = trail_point(goal["percent"])
        goal["next_step"] = next((i for i in goal["intentions"] if not i["done"]), None)
        goal["days_left"] = ((goal["target_date"] - date.today()).days
                             if goal["target_date"] else None)
    summary = {
        "goals": len(goals),
        "reached": sum(1 for goal in goals if goal["intentions"] and goal["percent"] == 100),
        "steps_done": sum(goal["done_count"] for goal in goals),
        "steps": sum(len(goal["intentions"]) for goal in goals),
        "habits": sum(len(goal["habits"]) for goal in goals),
    }
    return render_template("goals/index.html", goals=goals, summary=summary, trail=TRAIL)


# Example goals offered on the form: (title, why it matters).
GOAL_IDEAS = [
    ("Run a half marathon", "Feel fit and strong, and prove I can do it."),
    ("Learn Spanish basics", "Hold a simple conversation on my next trip."),
    ("Read 12 books this year", "Spend less time on my phone and more on stories."),
    ("Save £1,000", "Have a safety net for emergencies."),
    ("Finish my dissertation", "Graduate with a project I'm proud of."),
]


def form_page(goal):
    return render_template("goals/form.html", goal=goal, trail=TRAIL, ideas=GOAL_IDEAS,
                           today=date.today(), climber=trail_point(0))


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        target_date = request.form["target_date"] or None
        if not title:
            flash("Please give the goal a title.")
            return form_page(None)
        execute("INSERT INTO goals (user_id, title, description, target_date) "
                "VALUES (%s, %s, %s, %s)",
                (g.user["id"], title, description, target_date))
        flash("Goal added.")
        return redirect(url_for("goals.index"))
    return form_page(None)


@bp.route("/<int:goal_id>/edit", methods=["GET", "POST"])
@login_required
def edit(goal_id):
    goal = get_goal(goal_id)
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        target_date = request.form["target_date"] or None
        if not title:
            flash("Please give the goal a title.")
            return form_page(goal)
        execute("UPDATE goals SET title = %s, description = %s, target_date = %s "
                "WHERE id = %s",
                (title, description, target_date, goal_id))
        flash("Goal saved.")
        return redirect(url_for("goals.index"))
    return form_page(goal)


@bp.route("/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete(goal_id):
    get_goal(goal_id)
    execute("DELETE FROM goals WHERE id = %s", (goal_id,))
    flash("Goal deleted.")
    return redirect(url_for("goals.index"))