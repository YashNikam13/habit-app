import os

from dotenv import load_dotenv
from flask import Flask, render_template, session
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

import auth
import db
import demo
import goals
import guide
import habits
import intentions
import phone
import stats
import today
import zeus
from quotes import QUOTES

load_dotenv()

csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Add it to your .env file.")
    app.config["DATABASE_URL"] = os.environ.get(
        "DATABASE_URL", "postgresql://habit:habit@localhost:5432/habit_app")

    # Login cookies can't be read by JavaScript and aren't sent with requests
    # started by other websites.
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # PRODUCTION=1 is set on the hosting service. The app then sits behind the
    # host's HTTPS proxy, so it trusts the proxy's headers and only sends the
    # login cookie over HTTPS.
    if os.environ.get("PRODUCTION") == "1":
        app.config["SESSION_COOKIE_SECURE"] = True
        app.config["PREFERRED_URL_SCHEME"] = "https"
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    csrf.init_app(app)
    db.init_app(app)
    demo.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(goals.bp)
    app.register_blueprint(habits.bp)
    app.register_blueprint(intentions.bp)
    app.register_blueprint(today.bp)
    app.register_blueprint(phone.bp)
    app.register_blueprint(guide.bp)
    app.register_blueprint(zeus.bp)
    app.register_blueprint(stats.bp)
    zeus.init_app(app)

    @app.route("/")
    def home():
        quote = None
        index = session.pop("goodbye_quote", None)
        if isinstance(index, int) and 0 <= index < len(QUOTES):
            quote = QUOTES[index]
        showcase = [
            zeus.preset_look(robe="robe-purple", head="head-helmet", bolt="bolt-fire",
                             extra="extra-eagle", aura="aura-sunrise"),
            zeus.preset_look(head="head-crown", extra="extra-cape", aura="aura-stars"),
            zeus.preset_look(robe="robe-sky", bolt="bolt-blue", extra="extra-shield",
                             aura="aura-clouds"),
        ]
        return render_template("home.html", quote=quote, default_look=zeus.preset_look(),
                               showcase=showcase, rules=(zeus.HABIT_BOLTS, zeus.INTENTION_BOLTS,
                                                         zeus.STREAK_BONUS))

    register_error_pages(app)
    return app


ERRORS = {
    400: ("Something went wrong with that request",
          "The form or link didn't send what the app expected. Please go back and try again."),
    404: ("Page not found",
          "That page doesn't exist, or it belongs to another account."),
    405: ("That didn't work",
          "This page can't be opened that way. Please use the buttons in the app."),
    500: ("Something went wrong on our side",
          "Sorry, the app hit an unexpected problem. Please try again in a moment."),
}


def register_error_pages(app):
    def show(code):
        title, message = ERRORS[code]
        return render_template("error.html", code=code, title=title, message=message), code

    for code in ERRORS:
        app.register_error_handler(code, lambda error, code=code: show(code))

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template(
            "error.html", code=400, title="This form has expired",
            message="For your safety, forms only work for a limited time. "
                    "Please go back, refresh the page and try again."), 400


app = create_app()