from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import login_required
from db import execute, query
from goals import owned_goal_id

bp = Blueprint("intentions", __name__, url_prefix="/intentions")


def get_intention(intention_id):
    intention = query("SELECT * FROM intentions WHERE id = %s AND user_id = %s",
                      (intention_id, g.user["id"]), one=True)
    if intention is None:
        abort(404)
    return intention


def read_form():
    title = request.form["title"].strip()
    goal_id = owned_goal_id(request.form["goal_id"])
    if goal_id is None:
        abort(400)
    due_date = request.form["due_date"]
    due_time = request.form["due_time"] or None
    return title, goal_id, due_date, due_time


def user_goals():
    return query("SELECT id, title FROM goals WHERE user_id = %s ORDER BY title",
                 (g.user["id"],))


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    goals = user_goals()
    if not goals:
        flash("Add a goal first: every intention belongs to a goal.")
        return redirect(url_for("goals.create"))
    if request.method == "POST":
        title, goal_id, due_date, due_time = read_form()
        if not title:
            flash("Please give the intention a title.")
            return render_template("intentions/form.html", intention=None, goals=goals)
        execute("INSERT INTO intentions (user_id, title, goal_id, due_date, due_time) "
                "VALUES (%s, %s, %s, %s, %s)",
                (g.user["id"], title, goal_id, due_date, due_time))
        flash("Intention added.")
        return redirect(url_for("today.index"))
    return render_template("intentions/form.html", intention=None, goals=goals)


@bp.route("/<int:intention_id>/edit", methods=["GET", "POST"])
@login_required
def edit(intention_id):
    intention = get_intention(intention_id)
    if request.method == "POST":
        title, goal_id, due_date, due_time = read_form()
        if not title:
            flash("Please give the intention a title.")
            return render_template("intentions/form.html", intention=intention, goals=user_goals())
        execute("UPDATE intentions SET title = %s, goal_id = %s, due_date = %s, due_time = %s "
                "WHERE id = %s",
                (title, goal_id, due_date, due_time, intention_id))
        flash("Intention saved.")
        return redirect(url_for("today.index"))
    return render_template("intentions/form.html", intention=intention, goals=user_goals())


@bp.route("/<int:intention_id>/delete", methods=["POST"])
@login_required
def delete(intention_id):
    get_intention(intention_id)
    execute("DELETE FROM intentions WHERE id = %s", (intention_id,))
    flash("Intention deleted.")
    return redirect(url_for("today.index"))