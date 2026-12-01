from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import login_required
from db import execute, query

bp = Blueprint("goals", __name__, url_prefix="/goals")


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
        goal["done_count"] = sum(1 for intention in goal["intentions"] if intention["done"])
    return render_template("goals/index.html", goals=goals)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        target_date = request.form["target_date"] or None
        if not title:
            flash("Please give the goal a title.")
            return render_template("goals/form.html", goal=None)
        execute("INSERT INTO goals (user_id, title, description, target_date) "
                "VALUES (%s, %s, %s, %s)",
                (g.user["id"], title, description, target_date))
        flash("Goal added.")
        return redirect(url_for("goals.index"))
    return render_template("goals/form.html", goal=None)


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
            return render_template("goals/form.html", goal=goal)
        execute("UPDATE goals SET title = %s, description = %s, target_date = %s "
                "WHERE id = %s",
                (title, description, target_date, goal_id))
        flash("Goal saved.")
        return redirect(url_for("goals.index"))
    return render_template("goals/form.html", goal=goal)


@bp.route("/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete(goal_id):
    get_goal(goal_id)
    execute("DELETE FROM goals WHERE id = %s", (goal_id,))
    flash("Goal deleted.")
    return redirect(url_for("goals.index"))