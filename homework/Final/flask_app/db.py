# flask_app/db.py

import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "when2meet_final.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        cur = conn.cursor()

        cur.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                start_date TEXT NOT NULL,   -- YYYY-MM-DD
                end_date TEXT NOT NULL,     -- YYYY-MM-DD
                start_time TEXT NOT NULL,   -- HH:MM (24h)
                end_time TEXT NOT NULL,     -- HH:MM (24h)
                creator_id INTEGER NOT NULL,
                FOREIGN KEY (creator_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS event_invites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                email TEXT NOT NULL,
                FOREIGN KEY (event_id) REFERENCES events(id)
            );

            CREATE TABLE IF NOT EXISTS availability (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                day_index INTEGER NOT NULL,
                slot_index INTEGER NOT NULL,
                status TEXT NOT NULL,
                UNIQUE (event_id, user_id, day_index, slot_index),
                FOREIGN KEY (event_id) REFERENCES events(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            """
        )

        conn.commit()
