"""SQLite persistence in the app's private documents folder."""
import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime

import flet as ft
from models import Reminder, User


def _pbkdf2_hmac_sha256(password: bytes, salt: bytes, iterations: int) -> bytes:
    """Compute one-block PBKDF2-HMAC-SHA256 as specified by RFC 8018."""
    if iterations < 1:
        raise ValueError("iterations must be positive")

    # PBKDF2 block index starts at 1. The app's SHA-256 digest needs one block.
    u_value = hmac.digest(password, salt + b"\x00\x00\x00\x01", "sha256")
    result = int.from_bytes(u_value, "big")
    for _ in range(1, iterations):
        u_value = hmac.digest(password, u_value, "sha256")
        result ^= int.from_bytes(u_value, "big")
    return result.to_bytes(hashlib.sha256().digest_size, "big")


class Storage:
    def __init__(self):
        self.paths = ft.StoragePaths()
        self.web = ft.context.page.web
        self.db = None

    async def open(self):
        # Browser preview has no app-private filesystem; APK uses durable SQLite.
        path = ':memory:' if self.web else os.path.join(await self.paths.get_application_documents_directory(), 'medicine_reminder.sqlite3')
        if path != ':memory:':
            os.makedirs(os.path.dirname(path), exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT UNIQUE COLLATE NOCASE, salt TEXT NOT NULL, password_hash TEXT NOT NULL, display_name TEXT NOT NULL, profile_notes TEXT DEFAULT '', created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reminders(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, medicine TEXT NOT NULL, dosage TEXT NOT NULL, start_date TEXT NOT NULL, time TEXT NOT NULL, repeat TEXT NOT NULL, custom_days TEXT DEFAULT '', notes TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1, snooze_until TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, reminder_id TEXT NOT NULL, event_type TEXT NOT NULL, event_at TEXT NOT NULL, event_day TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(user_id TEXT PRIMARY KEY, language TEXT NOT NULL DEFAULT 'en', notifications INTEGER NOT NULL DEFAULT 1, voice INTEGER NOT NULL DEFAULT 0);
        ''')
        self.db.commit()

    @staticmethod
    def hash_password(password: str, salt: str | None = None):
        """Return a salted PBKDF2-HMAC-SHA256 digest using pure Python stdlib APIs.

        hashlib.pbkdf2_hmac is missing in some Pyodide builds. This RFC 8018
        implementation deliberately uses only hmac and hashlib.sha256, and
        keeps the same 240,000 rounds and hex output as existing database rows.
        That means previously registered accounts continue to verify unchanged.
        """
        salt = salt or secrets.token_hex(16)
        digest = _pbkdf2_hmac_sha256(
            password.encode('utf-8'), bytes.fromhex(salt), iterations=240_000
        ).hex()
        return salt, digest

    def verify(self, username: str, password: str) -> User | None:
        row = self.db.execute('SELECT * FROM users WHERE username=?', (username.strip(),)).fetchone()
        if not row:
            return None
        candidate = self.hash_password(password, row['salt'])[1]
        if not secrets.compare_digest(candidate, row['password_hash']):
            return None
        return User(row['id'], row['username'], row['display_name'], row['profile_notes'])

    def add_guest(self):
        salt, digest = self.hash_password(secrets.token_urlsafe(24))
        self.db.execute('INSERT OR IGNORE INTO users VALUES(?,?,?,?,?,?,?)', ('guest','guest',salt,digest,'Guest','',datetime.now().isoformat()))
        self.db.execute('INSERT OR IGNORE INTO settings(user_id) VALUES(?)', ('guest',)); self.db.commit()

    def users(self):
        return [User(r['id'], r['username'], r['display_name'], r['profile_notes']) for r in self.db.execute('SELECT * FROM users ORDER BY username')]

    def add_user(self, user_id: str, username: str, password: str):
        salt, digest = self.hash_password(password)
        self.db.execute('INSERT INTO users VALUES(?,?,?,?,?,?,?)', (user_id, username.strip(), salt, digest, username.strip(), '', datetime.now().isoformat()))
        self.db.execute('INSERT INTO settings(user_id) VALUES(?)', (user_id,))
        self.db.commit()

    def change_password(self, user_id: str, password: str):
        salt, digest = self.hash_password(password)
        self.db.execute('UPDATE users SET salt=?, password_hash=? WHERE id=?', (salt, digest, user_id)); self.db.commit()

    def update_profile(self, user_id: str, name: str, notes: str):
        self.db.execute('UPDATE users SET display_name=?, profile_notes=? WHERE id=?', (name.strip(), notes.strip(), user_id)); self.db.commit()

    def delete_user(self, user_id: str):
        self.db.execute('DELETE FROM history WHERE user_id=?', (user_id,))
        self.db.execute('DELETE FROM users WHERE id=?', (user_id,)); self.db.commit()

    def delete_guest_data(self):
        self.db.execute('DELETE FROM reminders WHERE user_id=?', ('guest',))
        self.db.execute('DELETE FROM history WHERE user_id=?', ('guest',)); self.db.commit()

    def settings_for(self, user_id: str):
        row = self.db.execute('SELECT * FROM settings WHERE user_id=?', (user_id,)).fetchone()
        return {'language': row['language'], 'notifications': bool(row['notifications']), 'voice': bool(row['voice'])}

    def save_settings(self, user_id: str, settings: dict):
        self.db.execute('UPDATE settings SET language=?, notifications=?, voice=? WHERE user_id=?', (settings['language'], int(settings['notifications']), int(settings['voice']), user_id)); self.db.commit()

    def reminders_for(self, user_id: str):
        return [Reminder(r['id'], r['user_id'], r['medicine'], r['dosage'], r['start_date'], r['time'], r['repeat'], r['custom_days'], r['notes'], bool(r['active']), r['snooze_until']) for r in self.db.execute('SELECT * FROM reminders WHERE user_id=? AND active=1 ORDER BY time', (user_id,))]

    def save_reminder(self, r: Reminder):
        self.db.execute('''INSERT INTO reminders VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET medicine=excluded.medicine,dosage=excluded.dosage,start_date=excluded.start_date,time=excluded.time,repeat=excluded.repeat,custom_days=excluded.custom_days,notes=excluded.notes,active=excluded.active,snooze_until=excluded.snooze_until''', (r.id,r.user_id,r.medicine,r.dosage,r.start_date,r.time,r.repeat,r.custom_days,r.notes,int(r.active),r.snooze_until)); self.db.commit()

    def delete_reminder(self, reminder_id: str):
        self.db.execute('DELETE FROM reminders WHERE id=?', (reminder_id,)); self.db.execute('DELETE FROM history WHERE reminder_id=?', (reminder_id,)); self.db.commit()

    def record(self, user_id: str, reminder_id: str, kind: str):
        now = datetime.now()
        self.db.execute('INSERT INTO history(user_id,reminder_id,event_type,event_at,event_day) VALUES(?,?,?,?,?)', (user_id,reminder_id,kind,now.isoformat(),now.date().isoformat())); self.db.commit()

    def taken_today(self, user_id: str):
        return {r['reminder_id'] for r in self.db.execute("SELECT reminder_id FROM history WHERE user_id=? AND event_type='taken' AND event_day=?", (user_id,datetime.now().date().isoformat()))}

    def completed_count(self, user_id: str):
        return self.db.execute("SELECT COUNT(*) FROM history WHERE user_id=? AND event_type='taken'", (user_id,)).fetchone()[0]
