"""Zeus's Wardrobe: bolts earned for finished tasks, spent on outfits for Zeus.

Bolts are never stored as a running total. They are worked out from what the
user has actually done, so unticking a task takes its bolts back and ticking
the same task on and off can't earn extra:

    earned = 5 per habit completion
           + 10 per finished intention
           + 25 for every 7 completions in a row of the same habit
    balance = earned - price paid for every item bought
"""
from datetime import timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, url_for

from auth import login_required
from db import execute, query

bp = Blueprint("zeus", __name__, url_prefix="/zeus")

HABIT_BOLTS = 5
INTENTION_BOLTS = 10
STREAK_BONUS = 25
STREAK_LENGTH = 7

SLOTS = [("robe", "Robes"), ("head", "Headwear"), ("bolt", "Lightning bolts"),
         ("extra", "Companions & gear"), ("aura", "Backgrounds")]


def item(key, slot, name, price, **look):
    return {"key": key, "slot": slot, "name": name, "price": price, **look}


ITEMS = [
    item("robe-white", "robe", "Classic white robe", 0, fill="#e9ecef", trim="#c92a2a"),
    item("robe-sky", "robe", "Sky blue robe", 20, fill="#a5d8ff", trim="#1864ab"),
    item("robe-storm", "robe", "Storm grey robe", 30, fill="#868e96", trim="#212529"),
    item("robe-purple", "robe", "Royal purple robe", 40, fill="#7048e8", trim="#fcc419"),
    item("robe-gold", "robe", "Golden robe", 60, fill="#fcc419", trim="#862e9c"),
    item("head-laurel", "head", "Golden laurel", 0),
    item("head-none", "head", "Nothing", 0),
    item("head-crown", "head", "Golden crown", 50),
    item("head-helmet", "head", "Olympian helmet", 80),
    item("bolt-gold", "bolt", "Golden bolt", 0, fill="#fff3bf", edge="#fcc419"),
    item("bolt-blue", "bolt", "Ice bolt", 30, fill="#74c0fc", edge="#1c7ed6"),
    item("bolt-purple", "bolt", "Thunder bolt", 45, fill="#b197fc", edge="#7048e8"),
    item("bolt-fire", "bolt", "Fire bolt", 45, fill="#ff922b", edge="#e8590c"),
    item("extra-none", "extra", "Nothing", 0),
    item("extra-cape", "extra", "Red cape", 40),
    item("extra-shield", "extra", "Golden shield", 60),
    item("extra-eagle", "extra", "Eagle companion", 100),
    item("aura-none", "aura", "Storm sky", 0),
    item("aura-clouds", "aura", "Mount Olympus clouds", 25),
    item("aura-sunrise", "aura", "Sunrise", 35),
    item("aura-stars", "aura", "Starry night", 50),
]
CATALOGUE = {i["key"]: i for i in ITEMS}
DEFAULT_LOOK = {"robe": "robe-white", "head": "head-laurel", "bolt": "bolt-gold",
                "extra": "extra-none", "aura": "aura-none"}


def streak_bonuses(rows):
    """One bonus for every STREAK_LENGTH completions in a row of the same habit.
    rows: (habit_id, frequency, done_on), sorted by habit then date."""
    bonuses, run, last = 0, 0, None
    for habit_id, frequency, day in rows:
        step = timedelta(days=1 if frequency == "daily" else 7)
        if last and last[0] == habit_id and day - last[1] == step:
            run += 1
        else:
            run = 1
        if run % STREAK_LENGTH == 0:
            bonuses += 1
        last = (habit_id, day)
    return bonuses


def wallet(user_id):
    habit_done = query("SELECT count(*) AS n FROM habit_completions c "
                       "JOIN habits h ON h.id = c.habit_id WHERE h.user_id = %s",
                       (user_id,), one=True)["n"]
    intentions_done = query("SELECT count(*) AS n FROM intentions WHERE user_id = %s AND done",
                            (user_id,), one=True)["n"]
    rows = query("SELECT h.id, h.frequency, c.done_on FROM habit_completions c "
                 "JOIN habits h ON h.id = c.habit_id WHERE h.user_id = %s "
                 "ORDER BY h.id, c.done_on", (user_id,))
    streaks = streak_bonuses([(r["id"], r["frequency"], r["done_on"]) for r in rows])
    spent = query("SELECT coalesce(sum(price_paid), 0) AS n FROM zeus_owned WHERE user_id = %s",
                  (user_id,), one=True)["n"]
    earned = (habit_done * HABIT_BOLTS + intentions_done * INTENTION_BOLTS
              + streaks * STREAK_BONUS)
    return {"habits": habit_done, "intentions": intentions_done, "streaks": streaks,
            "earned": earned, "spent": spent, "balance": earned - spent}


def owned_keys(user_id):
    rows = query("SELECT item_key FROM zeus_owned WHERE user_id = %s", (user_id,))
    return {r["item_key"] for r in rows} | {i["key"] for i in ITEMS if i["price"] == 0}


def look_for(user_id):
    """The item worn in each slot, falling back to the defaults."""
    look = dict(DEFAULT_LOOK)
    for row in query("SELECT slot, item_key FROM zeus_outfit WHERE user_id = %s", (user_id,)):
        if row["item_key"] in CATALOGUE:
            look[row["slot"]] = row["item_key"]
    return {slot: CATALOGUE[key] for slot, key in look.items()}


def preset_look(**chosen):
    """A look built from item keys, e.g. preset_look(head="head-crown"), for showcases."""
    keys = dict(DEFAULT_LOOK, **chosen)
    return {slot: CATALOGUE[key] for slot, key in keys.items()}


def wear(user_id, chosen):
    execute("INSERT INTO zeus_outfit (user_id, slot, item_key) VALUES (%s, %s, %s) "
            "ON CONFLICT (user_id, slot) DO UPDATE SET item_key = EXCLUDED.item_key",
            (user_id, chosen["slot"], chosen["key"]))


def get_item(key):
    if key not in CATALOGUE:
        abort(404)
    return CATALOGUE[key]


@bp.route("/")
@login_required
def wardrobe():
    look = look_for(g.user["id"])
    return render_template("zeus/wardrobe.html", wallet=wallet(g.user["id"]),
                           owned=owned_keys(g.user["id"]), look=look, slots=SLOTS,
                           items=ITEMS, rules=(HABIT_BOLTS, INTENTION_BOLTS, STREAK_BONUS,
                                               STREAK_LENGTH))


@bp.route("/buy/<key>", methods=["POST"])
@login_required
def buy(key):
    chosen = get_item(key)
    if key in owned_keys(g.user["id"]):
        flash(f"Zeus already owns the {chosen['name'].lower()}.")
    elif wallet(g.user["id"])["balance"] < chosen["price"]:
        flash(f"You need {chosen['price']} ⚡ bolts for that. Finish a few more tasks!")
    else:
        execute("INSERT INTO zeus_owned (user_id, item_key, price_paid) VALUES (%s, %s, %s)",
                (g.user["id"], key, chosen["price"]))
        wear(g.user["id"], chosen)
        flash(f"Zeus is now wearing the {chosen['name'].lower()}! ⚡")
    return redirect(url_for("zeus.wardrobe"))


@bp.route("/wear/<key>", methods=["POST"])
@login_required
def wear_item(key):
    chosen = get_item(key)
    if key not in owned_keys(g.user["id"]):
        flash("Buy that item first.")
    else:
        wear(g.user["id"], chosen)
    return redirect(url_for("zeus.wardrobe"))


def init_app(app):
    @app.context_processor
    def zeus_for_templates():
        """Every page can show the user's Zeus and bolt balance."""
        user = getattr(g, "user", None)
        if not user:
            return {}
        return {"zeus_look": look_for(user["id"]), "bolts": wallet(user["id"])["balance"]}
