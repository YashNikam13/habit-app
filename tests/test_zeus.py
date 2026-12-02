from datetime import date, timedelta

from db import execute
from test_features import add_goal, add_habit, add_intention
from zeus import streak_bonuses

TODAY = date.today()


def give_completions(app, habit_id, days):
    with app.app_context():
        for n in days:
            execute("INSERT INTO habit_completions (habit_id, done_on) VALUES (%s, %s)",
                    (habit_id, TODAY - timedelta(days=n)))


def balance(client):
    page = client.get("/zeus/").get_data(as_text=True)
    return int(page.split("⚡ <strong>")[1].split("</strong>")[0])


def test_new_users_start_with_no_bolts_and_the_free_outfit(user):
    page = user.get("/zeus/").get_data(as_text=True)
    assert balance(user) == 0
    assert "Zeus in a classic white robe, golden laurel, holding a golden bolt" in page


def test_ticking_tasks_earns_bolts_and_unticking_takes_them_back(user):
    add_goal(user)
    add_habit(user)
    add_intention(user)
    response = user.post("/today/habit/1/done", follow_redirects=True)
    assert "+5 ⚡ bolts earned!" in response.get_data(as_text=True)
    user.post("/today/intention/1/done")
    assert balance(user) == 15
    user.post("/today/habit/1/done")
    user.post("/today/intention/1/done")
    assert balance(user) == 0


def test_ticking_on_and_off_cannot_farm_bolts(user):
    add_goal(user)
    add_habit(user)
    for _ in range(5):
        user.post("/today/habit/1/done")
    assert balance(user) == 5


def test_seven_in_a_row_gives_a_streak_bonus(app, user):
    add_goal(user)
    add_habit(user)
    give_completions(app, 1, range(7))
    assert balance(user) == 7 * 5 + 25


def test_streak_bonus_counts_every_full_run():
    day = date(2027, 1, 1)
    daily = [(1, "daily", day + timedelta(days=n)) for n in range(15)]
    weekly = [(2, "weekly", day + timedelta(weeks=n)) for n in range(7)]
    gap = [(3, "daily", day + timedelta(days=n)) for n in [0, 1, 2, 4, 5, 6, 7]]
    assert streak_bonuses(daily) == 2
    assert streak_bonuses(weekly) == 1
    assert streak_bonuses(gap) == 0


def test_buying_an_item_spends_bolts_and_wears_it(app, user, db):
    add_goal(user)
    add_habit(user)
    give_completions(app, 1, range(5))
    user.post("/zeus/buy/robe-sky")
    page = user.get("/zeus/").get_data(as_text=True)
    assert balance(user) == 25 - 20
    assert "Zeus in a sky blue robe" in page
    assert db("SELECT item_key, price_paid FROM zeus_owned") == \
        [{"item_key": "robe-sky", "price_paid": 20}]


def test_cannot_buy_without_enough_bolts(user, db):
    response = user.post("/zeus/buy/extra-eagle", follow_redirects=True)
    assert "You need 100 ⚡ bolts" in response.get_data(as_text=True)
    assert db("SELECT * FROM zeus_owned") == []


def test_cannot_buy_the_same_item_twice(app, user, db):
    add_goal(user)
    add_habit(user)
    give_completions(app, 1, range(10))
    user.post("/zeus/buy/robe-sky")
    user.post("/zeus/buy/robe-sky")
    assert len(db("SELECT * FROM zeus_owned")) == 1


def test_can_only_wear_owned_or_free_items(user):
    user.post("/zeus/wear/head-helmet")
    assert "Olympian helmet" not in user.get("/zeus/").get_data(as_text=True).split("aria-label=")[1][:120]
    user.post("/zeus/wear/head-none")
    assert "Zeus in a classic white robe, nothing" in user.get("/zeus/").get_data(as_text=True)


def test_unknown_items_are_not_found(user):
    assert user.post("/zeus/buy/thunder-cannon").status_code == 404
    assert user.post("/zeus/wear/thunder-cannon").status_code == 404


def test_wardrobe_needs_login(client):
    assert client.get("/zeus/").status_code == 302
    assert client.post("/zeus/buy/robe-sky").status_code == 302


def test_zeus_appears_on_today_and_in_the_guide(user):
    assert b"zeus-figure" in user.get("/today/").data
    assert b"zeus-figure" in user.get("/welcome/").data


def test_empty_lists_show_zeus_with_a_tip(user):
    today = user.get("/today/").get_data(as_text=True)
    assert today.count('class="zeus-says"') == 3
    assert "No habits yet? Start with one small thing" in today
    goals = user.get("/goals/").get_data(as_text=True)
    assert "Every journey starts with a destination." in goals


def test_icons_replace_emoji(user):
    page = user.get("/").get_data(as_text=True)
    assert 'class="ico ico-goal"' in page
    assert "🏔️" not in page


def test_buying_asks_for_confirmation_first(app, user):
    add_goal(user)
    add_habit(user)
    give_completions(app, 1, range(5))
    page = user.get("/zeus/").get_data(as_text=True)
    assert 'data-confirm-title="Buy the sky blue robe?"' in page
    assert "Buy · ⚡ 20" in page
