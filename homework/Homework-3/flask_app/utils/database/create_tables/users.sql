-- Users table for Homework 3 (MySQL-compatible)
CREATE TABLE IF NOT EXISTS users (
    email VARCHAR(255) PRIMARY KEY,    -- user's email (unique id)
    password_hash BLOB NOT NULL,       -- scrypt hash
    salt BLOB NOT NULL,                -- per-user salt
    role VARCHAR(20) NOT NULL DEFAULT 'guest' -- 'owner' or 'guest'
);
