# Habit Tracker

[![Tests](https://github.com/YashNikam13/habit-app/actions/workflows/tests.yml/badge.svg)](https://github.com/YashNikam13/habit-app/actions/workflows/tests.yml)

A web app that breaks long-term goals into small daily steps. You set goals, plan one-off intentions that move each goal forward, and build habits that repeat. Each day the app shows what's due and highlights your next task, and you tick things off as you go to keep your streaks alive.

I built it for my MSc project as a rebuild of my earlier HIT (Habit and Intention Tracker) project.

## Features

- You can sign up, log in, log out and edit your details. Passwords are hashed with Argon2. Logging out shows a short quote about habits.
- You can delete your account, which permanently removes all your data.
- Goals can be added, edited and deleted, each with an optional description and target date. Every goal lists its linked habits and intentions, with a progress bar showing how many of its intentions are done.
- Intentions are one-off tasks. Each one belongs to a goal and has a due date and an optional time.
- Habits repeat every day or once a week at a set time. A habit can be linked to a goal and can have a cue such as "After breakfast", based on the idea of implementation intentions.
- The Today page lists the day's tasks in time order with the next one highlighted. You can tick tasks off (and untick them), follow a progress bar for the day, and see missed intentions in an Overdue section.
- For each habit, the app shows your current streak, your best streak and your completion rate over the last 30 days.
- Errors such as a missing page show a friendly page in the app's style.
- An "Open on your phone" page shows a QR code that opens the app on a phone.
- **Zeus**, a guide character, welcomes new users and walks them through a first goal, intention and "After I ___, I will ___" habit. The guide can be replayed from the profile page.
- Finishing tasks earns **⚡ bolts** (+5 per habit, +10 per intention, +25 for every 7 in a row). Bolts are worked out from real completions, so unticking takes them back. They can be spent in **Zeus's Wardrobe** on robes, headwear, bolts, companions and backgrounds. The rewards are cosmetic only, and missing a day is never punished.
- The layout works on phones, the animations are kept subtle, and the app respects the "reduce motion" accessibility setting.

## Built with

| Part | Technology |
| --- | --- |
| Backend | Python, Flask (blueprints, Jinja templates) |
| Database | PostgreSQL, accessed with psycopg2 |
| Passwords | argon2-cffi |
| Form security | Flask-WTF (CSRF protection) |
| Settings | python-dotenv (`.env` file) |
| Frontend | HTML and CSS (no JavaScript framework) |

## How to run it

You'll need Python 3.10 or newer, PostgreSQL and Git. The commands below are for Windows PowerShell.

1. Clone the repository:
   ```powershell
   git clone https://github.com/YashNikam13/habit-app.git
   cd habit-app
   ```

2. Create a virtual environment, activate it and install the packages:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   python -m pip install -r requirements.txt
   ```

3. Create the database. Open SQL Shell (psql), log in as `postgres` and run:
   ```sql
   CREATE USER habit WITH PASSWORD 'habit';
   CREATE DATABASE habit_app OWNER habit;
   ```

4. Create a `.env` file in the project folder:
   ```
   DATABASE_URL=postgresql://habit:habit@localhost:5432/habit_app
   SECRET_KEY=change-this-to-a-long-random-string
   ```
   The app won't start without `SECRET_KEY`. To make a random one, run `python -c "import secrets; print(secrets.token_hex(32))"`.

5. Create the tables. Be careful: this deletes any existing data.
   ```powershell
   python -m flask --app app init-db
   ```
   If you already have the tables from an older version, run this instead. It adds any new columns and keeps your data:
   ```powershell
   python -m flask --app app upgrade-db
   ```

6. Start the app, then open http://127.0.0.1:5000 in your browser:
   ```powershell
   python -m flask --app app run
   ```

## Using it on your phone

Every page links to **Open on your phone** (`/phone`), which shows a QR code. Once the app is online, the code points to its public address. While it runs on your own computer, it points to the computer's Wi-Fi address instead; for that to work:

1. Connect the phone to the same Wi-Fi as the computer.
2. Start the app so other devices can reach it. Don't use `--debug` here, because the debugger must never be reachable from other devices:
   ```powershell
   python -m flask --app app run --host 0.0.0.0
   ```
3. If Windows asks whether to allow Python on the network, allow it for private networks only.

## Putting it online

The app is ready for hosting services such as Render:

- `gunicorn` runs it in production (`Procfile`, and `render.yaml` for Render's Blueprint option).
- On start-up, `flask --app app setup-db` creates the tables on a new database, or applies `upgrade.sql` to an existing one. It never deletes data.
- Set `SECRET_KEY`, `DATABASE_URL` and `PRODUCTION=1` on the host. With `PRODUCTION=1`, the app trusts the host's HTTPS proxy and only sends the login cookie over HTTPS.

## Running the tests

The tests use a separate database, `habit_app_test`, so your own data is never touched. Create it once (with the same user as above), then run:

```powershell
python -m pytest
```

GitHub Actions also runs every test on each push and pull request, using a fresh PostgreSQL database (see `.github/workflows/tests.yml`). The badge at the top of this page shows whether the latest run passed.

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Creates the Flask app, loads settings, and registers the blueprints and the home page |
| `db.py` | Database connection, the `query` and `execute` helpers, and the `init-db` command |
| `schema.sql` | The five tables: users, goals, intentions, habits, habit_completions |
| `upgrade.sql` | Adds newer columns to an existing database without deleting data |
| `auth.py` | Sign up, log in, log out, edit details, and the `login_required` check |
| `goals.py` | Goals list with linked items and progress; add, edit, delete |
| `habits.py` | Add, edit and delete habits, with frequency, time, goal and cue |
| `intentions.py` | Add, edit and delete intentions, each tied to a goal |
| `today.py` | Today's tasks, the next task, the overdue list, ticking off, streaks and statistics |
| `quotes.py` | Short habit quotes; one is shown on the home page after logging out |
| `phone.py` | The Open on your phone page with its QR code |
| `templates/` | Jinja HTML pages; `base.html` is the shared layout and `error.html` the error page |
| `static/style.css` | All styling and animations |
| `guide.py` | Zeus's welcome guide |
| `zeus.py` | Bolt rewards, the item catalogue and Zeus's Wardrobe |
| `templates/zeus/_character.html` | Zeus drawn as a layered SVG, so each outfit slot can change |
| `tests/` | Automated tests (pytest) |
| `.github/workflows/tests.yml` | Runs the tests on GitHub Actions |
| `Procfile`, `render.yaml` | How a hosting service starts the app |

## Security

- Passwords are only ever stored as Argon2 hashes.
- Every SQL query passes values through `%s` placeholders, which protects against SQL injection.
- Users can only see and change their own data. Asking for anyone else's id returns 404 Not Found, and habits and intentions can only be linked to your own goals.
- Deleting, ticking off and logging out go through POST forms, not links.
- Every form carries a CSRF token (Flask-WTF), so other websites can't submit forms on a user's behalf.
- The app refuses to start without a `SECRET_KEY`, so login cookies can't be signed with a guessable default.
- After 5 wrong passwords in a row, an account is locked for 15 minutes, which slows down password guessing.
- Deleting an account needs the password and removes all of the user's data (GDPR right to erasure).
- Login cookies are HttpOnly and SameSite=Lax, and HTTPS-only when hosted.
- Secrets are kept in `.env`, which is excluded from Git.

## Credits

- Home page photo by [Kien Virak] on [Pexels]: [https://www.pexels.com/photo/breathtaking-mountain-sunset-with-snow-caps-36928654/]
