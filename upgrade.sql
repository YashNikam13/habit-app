-- Brings an existing database up to date without deleting any data.
-- Safe to run more than once. Run it with: python -m flask --app app upgrade-db

-- Login lockout after repeated wrong passwords
ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_logins INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until TIMESTAMPTZ;
