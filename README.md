<div align="center">

# ⚡ Habit Tracker

**Turn big goals into small daily wins.**

[![Tests](https://github.com/YashNikam13/habit-app/actions/workflows/tests.yml/badge.svg)](https://github.com/YashNikam13/habit-app/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

[**Live demo**](https://habit-tracker-jmmf.onrender.com) · [Features](#features) · [Run it yourself](#run-it-yourself) · [Security](#security)

</div>

---

Habit Tracker is a web app that helps you reach long-term goals by breaking them into steps you can act on today. It is my MSc Advanced Computer Science and Cybersecurity project at the University of Strathclyde, and a full rebuild of my earlier HIT (Habit and Intention Tracker) idea.

The app is built around three ideas:

| | What it is | Example |
| --- | --- | --- |
| 🏔️ **Goal** | The destination you want to reach | *Run a half marathon* |
| 🎯 **Intention** | A one-off step on the way, with a due date | *Buy proper running shoes by Friday* |
| 🔁 **Habit** | Something you repeat daily or weekly, with an if-then cue | *After I wake up, I will stretch for 5 minutes* |

The if-then cues come from research on *implementation intentions* (Gollwitzer, 1999): linking a new habit to something you already do makes it far more likely to stick.

> **Note:** the live demo runs on Render's free plan, so the first visit after a quiet spell can take about a minute while the server wakes up.

<!--
## Screenshots

Add images to docs/screenshots/ and remove this comment to show them.

| Today | Goals | Streaks |
| --- | --- | --- |
| ![Today page](docs/screenshots/today.png) | ![Goals page](docs/screenshots/goals.png) | ![Streaks page](docs/screenshots/streaks.png) |
-->

## Features

### 📅 Today
- Everything due today, grouped into **Morning**, **Afternoon**, **Evening** and **Any time**.
- An **Up next** card for the next task, which you can tick off straight from the card.
- A progress ring that turns gold when the whole day is done, with a small celebration.
- Zeus greets you for the time of day and reacts to your progress.
- Missed intentions appear in an **Overdue** list, so nothing quietly disappears.

### 🏔️ Goals as mountains
- Each goal is drawn as a mountain. Its intentions are the trail, and a climber moves up as you finish them. When every step is done, the summit flag turns gold.
- Each goal card shows days left (amber when close, red when past), the next step, its intentions as a checklist and its linked habits.
- The **New goal** form shows a live preview of the mountain card as you type. It also offers example goals, quick target dates (1, 3, 6 or 12 months) and asks *why the goal matters to you*.

### 🔥 Streaks dashboard
- Current streak, best streak, all-time completion rate and total completions, for all habits or just one.
- A rolling 7-day completion-rate chart, completions by weekday, and a 12-week **chain** calendar.
- *This week vs last week*, bolts earned per week, and a table comparing every habit: recent days, completion rate and best weekday.
- **Zeus noticed:** plain-English insights such as *"You're strongest on Wednesdays and find Sundays hardest"*.
- **Milestone badges** for streaks of 3, 7, 14, 30, 50 and 100 days.

### ⚡ Zeus and rewards
- **Zeus**, a guide character, welcomes new users and walks them through their first goal, intention and if-then habit. The guide can be replayed from the profile page.
- Finishing tasks earns **bolts**: +5 per habit, +10 per intention and +25 for every 7 in a row.
- Bolts are spent in **Zeus's Wardrobe** on 21 items: robes, headwear, lightning bolts, companions and backgrounds.
- Bolts are always worked out from real completions, so unticking a task takes its bolts back. Rewards are cosmetic only, and missing a day is never punished.

### ✨ Everything else
- Logging out shows a **See you soon** page with a summary of your day and a quote about habits.
- An app-style navigation bar that becomes a bottom tab bar on phones.
- An **Open on your phone** page with a QR code.
- Friendly error pages, a styled confirm dialog for log out and delete, and support for the *reduce motion* accessibility setting.

## Built with

| Part | Technology |
| --- | --- |
| Backend | Python and Flask (blueprints, Jinja templates) |
| Database | PostgreSQL with psycopg2 (plain SQL, no ORM) |
| Security | argon2-cffi for passwords, Flask-WTF for CSRF protection |
| Frontend | HTML, CSS and a little plain JavaScript. Charts and Zeus are hand-drawn SVG, with no chart or UI library |
| Testing | pytest, run on every push by GitHub Actions |
| Hosting | Render (gunicorn and a managed PostgreSQL database) |

## Run it yourself

You'll need **Python 3.10+**, **PostgreSQL** and **Git**. The commands below are for Windows PowerShell.

**1. Get the code and install the packages**

```powershell
git clone https://github.com/YashNikam13/habit-app.git
cd habit-app
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

**2. Create the database.** Open SQL Shell (psql) as `postgres` and run:

```sql
CREATE USER habit WITH PASSWORD 'habit';
CREATE DATABASE habit_app OWNER habit;
CREATE DATABASE habit_app_test OWNER habit;  -- used by the tests
```

**3. Add a `.env` file** in the project folder:

```
DATABASE_URL=postgresql://habit:habit@localhost:5432/habit_app
SECRET_KEY=paste-a-long-random-string-here
```

The app refuses to start without `SECRET_KEY`. You can generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

**4. Create the tables and start the app**

```powershell
python -m flask --app app setup-db
python -m flask --app app run
```

Then open http://127.0.0.1:5000.

`setup-db` is safe to run at any time. On an empty database it creates the tables, and on an existing one it only adds anything new. To wipe everything and start again, use `init-db` instead.

### Demo data

To see the app full of realistic data, for example for screenshots, create a demo account with three months of history:

```powershell
python -m flask --app app seed-demo --username demo
```

It asks you to choose a password, then creates goals at different stages, habits with a mix of streaks, and a dressed-up Zeus. Running it again rebuilds the account with fresh dates. Only that one account is ever touched.

### Open it on your phone

Every page links to **Open on your phone**, which shows a QR code. When the app runs on your own computer, start it with `--host 0.0.0.0` and connect the phone to the same Wi-Fi. Don't use `--debug` when doing this.

## Running the tests

```powershell
python -m pytest
```

There are **112 automated tests**. They cover:
- signing up, logging in and the account lockout
- access control between users
- goals, intentions and habits
- streak maths and the stats dashboard
- bolts and the wardrobe
- the guide, the goodbye page, the demo data, hosting settings and security headers.

The tests use the separate `habit_app_test` database, so your own data is never touched. GitHub Actions runs them on every push against a fresh PostgreSQL 16 database.

## Security

This is a cybersecurity MSc project, so security was designed in from the start:

| Risk | How the app handles it |
| --- | --- |
| Stolen password database | Passwords are stored only as **Argon2** hashes |
| SQL injection | Every query uses `%s` **placeholders**, never string building |
| Seeing other people's data (IDOR) | Every query is filtered by the logged-in user. Other users' ids return **404**, and habits and intentions can only be linked to your own goals |
| Cross-site request forgery | Every form carries a **CSRF token**, and actions that change data only accept POST |
| Password guessing | **5 wrong passwords lock the account for 15 minutes** |
| Someone using a logged-in session | Changing the password needs the **current password**, and wrong guesses count towards the same lockout |
| Session theft | Cookies are **HttpOnly** and **SameSite=Lax**, and **HTTPS-only** when hosted |
| Weak or leaked secrets | The app won't start without a `SECRET_KEY`. Secrets live in `.env`, which is never committed |
| Right to erasure (GDPR) | Users can delete their account, after confirming their password, and all their data goes with it |
| Cross-site scripting | Jinja escapes all output, and the live previews write text with `textContent`, never `innerHTML` |
| Clickjacking and injected content | Every page sends a **Content-Security-Policy**, `X-Frame-Options: DENY` and `X-Content-Type-Options: nosniff`, plus **HSTS** when hosted. An OWASP ZAP baseline scan was used to check them |

## Deploying

The repository includes a **Render Blueprint** (`render.yaml`) that creates the web service and its database in one step. In the Render dashboard, choose **New → Blueprint** and pick this repository.

On every start, `setup-db` brings the database up to date without deleting data. Set `PRODUCTION=1` on the host so the app trusts the HTTPS proxy and sends secure cookies only.

## Project structure

```
habit-app/
├── app.py             App factory, settings, home page and error pages
├── db.py              Database helpers and the init-db, upgrade-db and setup-db commands
├── schema.sql         All tables (upgrade.sql adds new ones to an existing database)
├── auth.py            Sign up, log in and out, goodbye page, profile and account lockout
├── goals.py           Goals, progress and the mountain trail
├── intentions.py      One-off steps tied to a goal
├── habits.py          Daily and weekly habits with if-then cues
├── today.py           Today's plan, ticking off, streak maths and Zeus's messages
├── stats.py           The Streaks dashboard: charts, insights and badges
├── zeus.py            Bolts, the item catalogue and Zeus's Wardrobe
├── guide.py           Zeus's welcome walk-through
├── phone.py           QR code page
├── demo.py            The seed-demo command
├── quotes.py          Quotes for the goodbye page
├── templates/         Jinja pages (Zeus is drawn in zeus/_character.html)
├── static/            style.css and small scripts
└── tests/             pytest suite
```

## Author

Made by [@YashNikam13](https://github.com/YashNikam13) for an MSc in Advanced Computer Science and Cybersecurity at the University of Strathclyde.
