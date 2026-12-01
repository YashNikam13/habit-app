DROP TABLE IF EXISTS zeus_outfit;
DROP TABLE IF EXISTS zeus_owned;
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

-- Zeus's Wardrobe: items bought (with the price paid) and the item worn in each slot
CREATE TABLE IF NOT EXISTS zeus_owned (
    user_id    INTEGER     NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_key   VARCHAR(40) NOT NULL,
    price_paid INTEGER     NOT NULL CHECK (price_paid >= 0),
    PRIMARY KEY (user_id, item_key)
);

CREATE TABLE IF NOT EXISTS zeus_outfit (
    user_id  INTEGER     NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slot     VARCHAR(10) NOT NULL,
    item_key VARCHAR(40) NOT NULL,
    PRIMARY KEY (user_id, slot)
);
