import functools

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from psycopg2.errors import UniqueViolation

from db import execute, get_db, query
from quotes import random_quote_index

ph = PasswordHasher()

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
            return redirect(url_for("today.index"))

    return render_template("auth/signup.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = query("SELECT * FROM users WHERE username = %s", (username,), one=True)

        try:
            password_ok = user is not None and ph.verify(user["password_hash"], password)
        except VerifyMismatchError:
            password_ok = False

        if not password_ok:
            flash("Wrong username or password.")
        else:
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Welcome back, {user['username']}!")
            return redirect(url_for("today.index"))

    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    # The home page shows this quote once, then removes it from the session.
    session["goodbye_quote"] = random_quote_index()
    flash("You have been logged out.")
    return redirect(url_for("home"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        full_name = request.form["full_name"].strip()
        new_password = request.form["new_password"]

        if query("SELECT id FROM users WHERE email = %s AND id <> %s",
                 (email, g.user["id"]), one=True):
            flash("That email is used by another account.")
        elif new_password and len(new_password) < 8:
            flash("New password must be at least 8 characters.")
        else:
            execute("UPDATE users SET email = %s, full_name = %s WHERE id = %s",
                    (email, full_name, g.user["id"]))
            if new_password:
                execute("UPDATE users SET password_hash = %s WHERE id = %s",
                        (ph.hash(new_password), g.user["id"]))
            flash("Your details have been saved.")
            return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html")