CREATE TABLE IF NOT EXISTS message (
    id INTEGER PRIMARY KEY,
    channel_id INTEGER NOT NULL,
    server_id INTEGER NOT NULL,
    url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS author (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auction (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER UNIQUE,
    name TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT "closed" CHECK (state in ("closed", "open")),
    author_id INTEGER NOT NULL,
    language TEXT NOT NULL DEFAULT "en",
    type TEXT NOT NULL CHECK (type IN ("english", "roll")),
    image_url TEXT,
    url TEXT,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ends_at TIMESTAMP DEFAULT NULL,
    FOREIGN KEY (message_id) REFERENCES message(id) ON DELETE CASCADE,
    FOREIGN KEY (author_id) REFERENCES author(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS bid (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    author_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    auction_id INTEGER NOT NULL,
    tie_breaker INTEGER NOT NULL CHECK (tie_breaker IN (0, 1)),
    FOREIGN KEY (auction_id) REFERENCES auction(id) ON DELETE CASCADE,
    FOREIGN KEY (author_id) REFERENCES author(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS roll_params (
    auction_id INTEGER NOT NULL UNIQUE,
    min_value INTEGER NOT NULL CHECK (min_value >= 0),
    max_value INTEGER NOT NULL CHECK (max_value >= min_value),
    FOREIGN KEY (auction_id) REFERENCES auction(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS english_params (
    auction_id INTEGER NOT NULL UNIQUE,
    min_bid_increment REAL NOT NULL CHECK (min_bid_increment >= 0),
    starting_price REAL NOT NULL CHECK (starting_price >= 0),
    FOREIGN KEY (auction_id) REFERENCES auction(id) ON DELETE CASCADE
);