"""Your streak: statistics and charts for one habit or for all of them.

Everything is worked out from habit_completions, which stores the day a habit
was ticked (not the time). A habit counts as "due" on a day from its first
completion onwards, using the same daily/weekly rule as the Today page.
"""
from datetime import date, timedelta

from flask import Blueprint, abort, g, render_template, request

from auth import login_required
from db import query
from today import best_streak, is_due, streak
from zeus import HABIT_BOLTS

bp = Blueprint("stats", __name__, url_prefix="/stats")

CHART_DAYS = 90        # how far back the completion-rate line goes
ROLLING_DAYS = 7       # each point on the line is the rate over this many days
HEATMAP_WEEKS = 12
WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"]
WEEKDAY_NAMES = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays",
                 "Saturdays", "Sundays"]

# Chart sizes in SVG units
LINE_W, LINE_H = 600, 150
BAR_W, BAR_H = 280, 140


def daily_counts(habits, done_days, start, end):
    """{day: (due, done)} for every day from start to end, over the given habits.
    A habit only counts from the day of its first completion."""
    counts = {}
    day = start
    while day <= end:
        due = done = 0
        for habit in habits:
            days = done_days[habit["id"]]
            if days and min(days) <= day and is_due(habit, day):
                due += 1
                done += day in days
        counts[day] = (due, done)
        day += timedelta(days=1)
    return counts


def summary(habits, done_days, today):
    """Best streak, current streak, all-time completion rate and total completions."""
    all_days = [day for habit in habits for day in done_days[habit["id"]]]
    if not all_days:
        return {"best": 0, "current": 0, "rate": 0, "completions": 0, "since": None}
    counts = daily_counts(habits, done_days, min(all_days), today)
    # Today only counts once it is done, so an unticked task doesn't lower the rate yet.
    due = sum(d for day, (d, n) in counts.items() if day < today) + counts[today][1]
    done = sum(n for d, n in counts.values())
    return {
        "best": max(best_streak(habit, done_days[habit["id"]]) for habit in habits),
        "current": max(streak(habit, done_days[habit["id"]], today) for habit in habits),
        "rate": round(done / due * 100, 1) if due else 0,
        "completions": len(all_days),
        "since": min(all_days),
    }


def rate_line(habits, done_days, today):
    """Points for the rolling completion-rate chart, from the first completion
    (at most CHART_DAYS ago) to today."""
    all_days = [day for habit in habits for day in done_days[habit["id"]]]
    if not all_days:
        return None
    start = max(min(all_days), today - timedelta(days=CHART_DAYS - 1))
    counts = daily_counts(habits, done_days, start - timedelta(days=ROLLING_DAYS), today)
    days = [start + timedelta(days=i) for i in range((today - start).days + 1)]
    points = []
    for i, day in enumerate(days):
        window = [counts[day - timedelta(days=k)] for k in range(ROLLING_DAYS)]
        due = sum(d for d, n in window) - (window[0][0] - window[0][1] if day == today else 0)
        done = sum(n for d, n in window)
        rate = done / due if due else 0
        x = LINE_W * i / max(len(days) - 1, 1)
        y = LINE_H - 8 - rate * (LINE_H - 16)
        points.append({"x": round(x, 1), "y": round(y, 1), "day": day,
                       "rate": round(rate * 100)})
    line = " ".join(f"{p['x']},{p['y']}" for p in points)
    area = f"M0,{LINE_H} L{line.replace(' ', ' L')} L{points[-1]['x']},{LINE_H} Z"
    step = LINE_W / max(len(days) - 1, 1)
    return {"points": points, "line": line, "area": area, "start": start,
            "length": len(days), "step": round(step, 2)}


def weekday_bars(habits, done_days):
    """Completions on each day of the week, Monday first."""
    totals = [0] * 7
    for habit in habits:
        for day in done_days[habit["id"]]:
            totals[day.weekday()] += 1
    top = max(totals) or 1
    gap = BAR_W / 7
    return [{"label": WEEKDAYS[i], "name": WEEKDAY_NAMES[i], "count": count,
             "x": round(gap * i + gap / 2, 1),
             "h": round((BAR_H - 24) * count / top, 1)} for i, count in enumerate(totals)]


def heatmap(habits, done_days, today):
    """HEATMAP_WEEKS columns of Monday-to-Sunday cells ending this week.
    level 0-4 is the share of due habits done that day; None is a future day."""
    start = today - timedelta(days=today.weekday() + 7 * (HEATMAP_WEEKS - 1))
    counts = daily_counts(habits, done_days, start, today)
    weeks = []
    for w in range(HEATMAP_WEEKS):
        week = []
        for d in range(7):
            day = start + timedelta(days=7 * w + d)
            if day > today:
                week.append({"day": day, "level": None})
                continue
            due, done = counts[day]
            share = done / due if due else 0
            level = 0 if done == 0 else 1 + min(3, int(share * 3.999))
            week.append({"day": day, "level": level, "due": due, "done": done})
        weeks.append(week)
    return weeks


# Streak milestones: (days in a row, badge name). Named after Zeus's storms.
BADGES = [(3, "Spark"), (7, "Thunderclap"), (14, "Storm"), (30, "Olympian"),
          (50, "Titan"), (100, "King of the gods")]
SPARK_DAYS = 14        # days shown in each habit's row of dots
BOLT_WEEKS = 8


def rate(counts, today):
    """Share of due habits done, as a percentage; today counts only once done."""
    due = sum(d if day < today else n for day, (d, n) in counts.items())
    done = sum(n for d, n in counts.values())
    return round(done / due * 100) if due else None


def weekday_rates(habits, done_days, today):
    """Completion % for each weekday, Monday first (None if never due that day)."""
    all_days = [day for habit in habits for day in done_days[habit["id"]]]
    if not all_days:
        return [None] * 7
    counts = daily_counts(habits, done_days, min(all_days), today)
    return [rate({day: c for day, c in counts.items() if day.weekday() == w}, today)
            for w in range(7)]


def habit_rows(habits, done_days, today):
    """One row per habit for the table: streak, rate, best weekday and recent days."""
    rows = []
    for habit in habits:
        days = done_days[habit["id"]]
        recent = []
        for k in range(SPARK_DAYS - 1, -1, -1):
            day = today - timedelta(days=k)
            state = ("done" if day in days else
                     "rest" if not is_due(habit, day) else
                     "today" if day == today else "missed")
            recent.append({"day": day, "state": state})
        rates = weekday_rates([habit], done_days, today)
        known = [(r, w) for w, r in enumerate(rates) if r is not None]
        best_day = (WEEKDAY_NAMES[max(known)[1]] if known and habit["frequency"] == "daily"
                    else None)
        summary_row = summary([habit], done_days, today)
        rows.append({"habit": habit, "streak": summary_row["current"],
                     "rate": summary_row["rate"], "best_day": best_day, "recent": recent})
    return rows


def badges(best):
    """Every milestone, marked as earned or with how many more days it needs."""
    return [{"days": days, "name": name, "earned": best >= days, "left": max(days - best, 0)}
            for days, name in BADGES]


def week_compare(habits, done_days, today):
    """Completion % this week so far (from Monday) and for the whole of last week."""
    monday = today - timedelta(days=today.weekday())
    this_week = daily_counts(habits, done_days, monday, today)
    last_week = daily_counts(habits, done_days, monday - timedelta(days=7),
                             monday - timedelta(days=1))
    now, before = rate(this_week, today), rate(last_week, today)
    change = now - before if now is not None and before is not None else None
    return {"now": now, "before": before, "change": change}


def bolts_by_week(habits, done_days, today):
    """Bolts earned from habit ticks in each of the last BOLT_WEEKS weeks."""
    monday = today - timedelta(days=today.weekday())
    weeks = []
    for w in range(BOLT_WEEKS - 1, -1, -1):
        start = monday - timedelta(days=7 * w)
        ticks = sum(1 for habit in habits for day in done_days[habit["id"]]
                    if start <= day < start + timedelta(days=7))
        weeks.append({"start": start, "bolts": ticks * HABIT_BOLTS})
    top = max(week["bolts"] for week in weeks) or 1
    for week in weeks:
        week["h"] = round(100 * week["bolts"] / top)
    return weeks


def insights(habits, done_days, today, rows, compare):
    """A few plain-language observations, only where there is enough data to say them."""
    notes = []
    rates = weekday_rates(habits, done_days, today)
    known = [(r, w) for w, r in enumerate(rates) if r is not None]
    if len(known) >= 4:
        best, worst = max(known), min(known)
        if best[0] - worst[0] >= 10:
            notes.append(("best", f"You're strongest on {WEEKDAY_NAMES[best[1]]} "
                                  f"({best[0]}%) and find {WEEKDAY_NAMES[worst[1]]} "
                                  f"hardest ({worst[0]}%)."))
        else:
            notes.append(("best", "You're steady across the week, with no weak day."))
    if compare["change"] is not None:
        if compare["change"] > 0:
            notes.append(("streak", f"This week is {compare['change']}% better than last week. "
                                    "Keep it going!"))
        elif compare["change"] < 0:
            notes.append(("weekly", f"This week is {-compare['change']}% behind last week. "
                                    "A couple of ticks will close the gap."))
        else:
            notes.append(("weekly", "This week is matching last week exactly."))
    scored = [row for row in rows if row["habit"]["id"] in {h["id"] for h in habits}
              and done_days[row["habit"]["id"]]]
    if len(scored) >= 2:
        top = max(scored, key=lambda row: row["rate"])
        notes.append(("habit", f"Your most consistent habit is "
                               f"“{top['habit']['title']}” at {top['rate']:g}%."))
    at_risk = [row for row in scored if row["streak"] >= 3
               and row["recent"][-1]["state"] == "today"]
    if at_risk:
        row = max(at_risk, key=lambda row: row["streak"])
        notes.append(("streak", f"Tick “{row['habit']['title']}” today to keep "
                                f"your {row['streak']}-day chain alive."))
    return notes


@bp.route("/")
@login_required
def index():
    habits = query("SELECT * FROM habits WHERE user_id = %s ORDER BY title", (g.user["id"],))
    selected = None
    if request.args.get("habit"):
        selected = next((h for h in habits if str(h["id"]) == request.args["habit"]), None)
        if selected is None:
            abort(404)
    rows = query("SELECT c.habit_id, c.done_on FROM habit_completions c "
                 "JOIN habits h ON h.id = c.habit_id WHERE h.user_id = %s", (g.user["id"],))
    done_days = {habit["id"]: set() for habit in habits}
    for row in rows:
        done_days[row["habit_id"]].add(row["done_on"])

    shown = [selected] if selected else habits
    today = date.today()
    stats = summary(shown, done_days, today) if shown else None
    rows = habit_rows(habits, done_days, today)
    compare = week_compare(shown, done_days, today)
    return render_template(
        "stats.html", habits=habits, selected=selected, stats=stats, rows=rows,
        badges=badges(stats["best"] if stats else 0), compare=compare,
        bolt_weeks=bolts_by_week(shown, done_days, today),
        insights=insights(shown, done_days, today, rows, compare),
        line=rate_line(shown, done_days, today),
        bars=weekday_bars(shown, done_days), heatmap=heatmap(shown, done_days, today),
        today=today, sizes={"line_w": LINE_W, "line_h": LINE_H,
                            "bar_w": BAR_W, "bar_h": BAR_H})
