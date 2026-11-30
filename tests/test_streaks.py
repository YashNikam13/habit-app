from datetime import date, timedelta

from today import best_streak, completion_rate, is_due, streak

TODAY = date(2026, 11, 30)  # a Monday
DAILY = {"frequency": "daily", "day_of_week": None}
WEEKLY = {"frequency": "weekly", "day_of_week": 0}  # every Monday


def days_ago(*numbers):
    return {TODAY - timedelta(days=n) for n in numbers}


def test_daily_habit_is_due_every_day():
    assert is_due(DAILY, TODAY)
    assert is_due(DAILY, TODAY + timedelta(days=3))


def test_weekly_habit_is_due_only_on_its_day():
    assert is_due(WEEKLY, TODAY)
    assert not is_due(WEEKLY, TODAY + timedelta(days=1))


def test_streak_counts_back_from_yesterday_when_today_not_done():
    assert streak(DAILY, days_ago(1, 2, 3), TODAY) == 3


def test_streak_includes_today_when_done():
    assert streak(DAILY, days_ago(0, 1, 2, 3), TODAY) == 4


def test_streak_stops_at_a_gap():
    assert streak(DAILY, days_ago(1, 2, 4, 5, 6), TODAY) == 2


def test_streak_is_zero_with_no_completions():
    assert streak(DAILY, set(), TODAY) == 0


def test_weekly_streak_steps_back_a_week_at_a_time():
    assert streak(WEEKLY, days_ago(7, 14, 21), TODAY) == 3


def test_best_streak_finds_the_longest_run():
    assert best_streak(DAILY, days_ago(1, 2, 3, 6, 7, 8, 9, 10)) == 5
    assert best_streak(DAILY, days_ago(1, 2, 3, 4, 5, 8, 9)) == 5
    assert best_streak(DAILY, days_ago(1, 4, 5, 6, 9, 10)) == 3


def test_best_streak_is_zero_with_no_completions():
    assert best_streak(DAILY, set()) == 0


def test_completion_rate_counts_due_days_since_first_completion():
    # first done 10 days ago, done on 8 of those 10 days, today not done yet
    assert completion_rate(DAILY, days_ago(1, 2, 3, 6, 7, 8, 9, 10), TODAY) == 80


def test_completion_rate_is_zero_with_no_completions():
    assert completion_rate(DAILY, set(), TODAY) == 0


def test_completion_rate_only_looks_at_the_last_30_days():
    every_day_for_60_days = days_ago(*range(60))
    assert completion_rate(DAILY, every_day_for_60_days, TODAY) == 100