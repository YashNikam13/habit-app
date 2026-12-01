import click
import psycopg2
import psycopg2.extras
from flask import current_app, g
from flask.cli import with_appcontext


def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(current_app.config["DATABASE_URL"],
                                cursor_factory=psycopg2.extras.RealDictCursor)
    return g.db


def query(sql, params=(), one=False):
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=()):
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
    conn.commit()


def close_db(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@click.command("init-db")
@with_appcontext
def init_db_command():
    with current_app.open_resource("schema.sql") as f:
        execute(f.read().decode("utf-8"))
    click.echo("Database tables created.")


@click.command("upgrade-db")
@with_appcontext
def upgrade_db_command():
    with current_app.open_resource("upgrade.sql") as f:
        execute(f.read().decode("utf-8"))
    click.echo("Database is up to date. No data was deleted.")


@click.command("setup-db")
@with_appcontext
def setup_db_command():
    """Safe to run on every deploy: creates the tables only if they don't exist
    yet, otherwise just applies upgrade.sql. It never deletes data."""
    exists = query("SELECT to_regclass('public.users') IS NOT NULL AS found", one=True)["found"]
    name = "upgrade.sql" if exists else "schema.sql"
    with current_app.open_resource(name) as f:
        execute(f.read().decode("utf-8"))
    click.echo("Database upgraded." if exists else "Database tables created.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(upgrade_db_command)
    app.cli.add_command(setup_db_command)