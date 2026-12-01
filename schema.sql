DROP TABLE IF EXISTS habit_completions;
DROP TABLE IF EXISTS habits;
DROP TABLE IF EXISTS intentions;
DROP TABLE IF EXISTS goals;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT         NOT NULL,
    full_name     VARCHAR(100),
    failed_logins INTEGER      NOT NULL DEFAULT 0,
    locked_until  TIMESTAMPTZ
);

CREATE TABLE goals (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    target_date DATE
);

CREATE TABLE intentions (
    id        SERIAL PRIMARY KEY,
    user_id   INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    goal_id   INTEGER      NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    title     VARCHAR(200) NOT NULL,
    due_date  DATE         NOT NULL,
    due_time  TIME,
    done      BOOLEAN      NOT NULL DEFAULT FALSE
);

CREATE TABLE habits (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    goal_id     INTEGER      REFERENCES goals(id) ON DELETE SET NULL,
    title       VARCHAR(200) NOT NULL,
    cue       VARCHAR(200),
    frequency   VARCHAR(10)  NOT NULL CHECK (frequency IN ('daily', 'weekly')),
    day_of_week SMALLINT     CHECK (day_of_week BETWEEN 0 AND 6),
    time_of_day TIME         NOT NULL
);

CREATE TABLE habit_completions (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    done_on  DATE    NOT NULL,
    PRIMARY KEY (habit_id, done_on)
);