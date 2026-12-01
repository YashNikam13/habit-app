import os

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect

import auth
import db
import goals
import habits
import intentions
import today

load_dotenv()

csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Add it to your .env file.")
    app.config["DATABASE_URL"] = os.environ.get(
        "DATABASE_URL", "postgresql://habit:habit@localhost:5432/habit_app")

    csrf.init_app(app)
    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(goals.bp)
    app.register_blueprint(habits.bp)
    app.register_blueprint(intentions.bp)
    app.register_blueprint(today.bp)

    @app.route("/")
    def home():
        return render_template("home.html")

    return app


app = create_app()