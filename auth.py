import functools

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from psycopg2.errors import UniqueViolation

from db import execute, get_db, query
from quotes import random_quote_index

ph = PasswordHasher()

# After this many wrong passwords in a row, the account is locked for a while.
MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15

bp = Blueprint("auth", __name__)


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(**kwargs)
    return wrapped


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
    else:
        g.user = query("SELECT * FROM users WHERE id = %s", (user_id,), one=True)


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        full_name = request.form["full_name"].strip()
        password = request.form["password"]

        if not username or not email:
            flash("Please fill in a username and an email.")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.")
        elif query("SELECT id FROM users WHERE username = %s OR email = %s",
                   (username, email), one=True):
            flash("That username or email is already taken.")
        else:
            try:
                execute("INSERT INTO users (username, email, full_name, password_hash) "
                        "VALUES (%s, %s, %s, %s)",
                        (username, email, full_name, ph.hash(password)))
            except UniqueViolation:
                # Someone took the name between our check and the insert.
                get_db().rollback()
                flash("That username or email is already taken.")
                return render_template("auth/signup.html")
            user = query("SELECT id FROM users WHERE username = %s", (username,), one=True)
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Welcome, {username}! Your account is ready.")
            return redirect(url_for("guide.intro"))

    return render_template("auth/signup.html")


def password_matches(user, password):
    try:
        return ph.verify(user["password_hash"], password)
    except VerifyMismatchError:
        return False


def is_locked(user_id):
    return query("SELECT locked_until > now() AS locked FROM users WHERE id = %s",
                 (user_id,), one=True)["locked"] is True


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = query("SELECT *, locked_until > now() AS locked FROM users WHERE username = %s",
                     (username,), one=True)

        if user is not None and user["locked"]:
            flash(f"Too many wrong passwords. Please try again in {LOCK_MINUTES} minutes.")
            return render_template("auth/login.html")

        try:
            password_ok = user is not None and ph.verify(user["password_hash"], password)
        except VerifyMismatchError:
            password_ok = False

        if not password_ok:
            if user is not None:
                record_failed_login(user)
            flash("Wrong username or password.")
        else:
            execute("UPDATE users SET failed_logins = 0, locked_until = NULL WHERE id = %s",
                    (user["id"],))
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Welcome back, {user['username']}!")
            return redirect(url_for("today.index"))

    return render_template("auth/login.html")


def record_failed_login(user):
    failed = user["failed_logins"] + 1
    if failed >= MAX_FAILED_LOGINS:
        execute("UPDATE users SET failed_logins = 0, "
                "locked_until = now() + make_interval(mins => %s) WHERE id = %s",
                (LOCK_MINUTES, user["id"]))
    else:
        execute("UPDATE users SET failed_logins = %s WHERE id = %s", (failed, user["id"]))


@bp.route("/logout", methods=["POST"])
def logout():
    goodbye = {"quote": random_quote_index()}
    if g.user:
        # Imported here because today.py imports this module.
        from today import day_summary
        from zeus import look_for
        goodbye.update(day_summary(g.user["id"]), name=g.user["username"],
                       look={slot: item["key"] for slot, item in look_for(g.user["id"]).items()})
    session.clear()
    # The goodbye page shows this once, then removes it from the session.
    session["goodbye"] = goodbye
    return redirect(url_for("auth.goodbye"))


@bp.route("/goodbye")
def goodbye():
    from zeus import CATALOGUE, preset_look
    from quotes import QUOTES
    data = session.pop("goodbye", None)
    if not isinstance(data, dict) or g.user:
        return redirect(url_for("home"))
    index = data.get("quote")
    if not isinstance(index, int) or not 0 <= index < len(QUOTES):
        index = random_quote_index()
    look = {slot: key for slot, key in (data.get("look") or {}).items() if key in CATALOGUE}
    return render_template("auth/goodbye.html", data=data, quotes=QUOTES, index=index,
                           look=preset_look(**look))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        full_name = request.form["full_name"].strip()
        new_password = request.form["new_password"]
        current_password = request.form.get("current_password", "")

        if query("SELECT id FROM users WHERE email = %s AND id <> %s",
                 (email, g.user["id"]), one=True):
            flash("That email is used by another account.")
        elif new_password and len(new_password) < 8:
            flash("New password must be at least 8 characters.")
        elif new_password and is_locked(g.user["id"]):
            flash(f"Too many wrong passwords. Please try again in {LOCK_MINUTES} minutes.")
        elif new_password and not password_matches(g.user, current_password):
            # Someone at an unattended logged-in computer must not be able to take
            # over the account, so a new password needs the current one. Wrong
            # guesses count towards the same lockout as the login page.
            record_failed_login(g.user)
            flash("Your current password is wrong, so nothing was changed.")
        else:
            execute("UPDATE users SET email = %s, full_name = %s WHERE id = %s",
                    (email, full_name, g.user["id"]))
            if new_password:
                execute("UPDATE users SET password_hash = %s, failed_logins = 0 WHERE id = %s",
                        (ph.hash(new_password), g.user["id"]))
            flash("Your details have been saved.")
            return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html")


@bp.route("/profile/delete", methods=["POST"])
@login_required
def delete_account():
    """Delete the user and, through ON DELETE CASCADE, all of their data."""
    try:
        password_ok = ph.verify(g.user["password_hash"], request.form["password"])
    except VerifyMismatchError:
        password_ok = False

    if not password_ok:
        flash("Wrong password. Your account has not been deleted.")
        return redirect(url_for("auth.profile"))

    execute("DELETE FROM users WHERE id = %s", (g.user["id"],))
    session.clear()
    flash("Your account and all your data have been deleted.")
    return redirect(url_for("home"))
