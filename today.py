from flask import Blueprint, g, render_template

from auth import login_required
from db import query
from habits import DAYS

bp = Blueprint("today", __name__, url_prefix="/today")


@bp.route("/")
@login_required
def index():
    habits = query("SELECT * FROM habits WHERE user_id = %s", (g.user["id"],))
    intentions = query("SELECT * FROM intentions WHERE user_id = %s ORDER BY due_date, due_time",
                       (g.user["id"],))
    return render_template("today.html", habits=habits, intentions=intentions, days=DAYS)