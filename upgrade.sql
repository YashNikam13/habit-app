-- Brings an existing database up to date without deleting any data.
-- Safe to run more than once. Run it with: python -m flask --app app upgrade-db

-- Login lockout after repeated wrong passwords
ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_logins INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until TIMESTAMPTZ;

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
