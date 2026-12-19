import sqlite3
from datetime import datetime, timezone


class LeadStore:
    def __init__(self, db_path: str = "leads.db"):
        self.conn = sqlite3.connect(db_path, timeout=30.0)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA foreign_keys=ON;")
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link TEXT UNIQUE NOT NULL,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sent_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_id INTEGER NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
                chat_id TEXT NOT NULL,
                message_id INTEGER NOT NULL
            );
            """
        )
        self.conn.commit()

    def add_lead(self, link: str, source: str, title: str, description: str) -> int | None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.conn:
            cur = self.conn.execute(
                """
                INSERT OR IGNORE INTO leads (link, source, title, description, status, created_at)
                VALUES (?, ?, ?, ?, 'new', ?)
                """,
                (link, source, title, description, now),
            )
            if cur.rowcount == 0:
                return None
            return int(cur.lastrowid)

    def save_message(self, lead_id: int, chat_id: str | int, message_id: int) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO sent_messages (lead_id, chat_id, message_id) VALUES (?, ?, ?)",
                (lead_id, str(chat_id), int(message_id)),
            )

    def set_status(self, lead_id: int, status: str) -> dict | None:
        with self.conn:
            self.conn.execute(
                "UPDATE leads SET status = ? WHERE id = ?",
                (status, lead_id),
            )
        row = self.conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        return dict(row) if row else None

    def get_messages(self, lead_id: int) -> list[tuple[str, int]]:
        rows = self.conn.execute(
            "SELECT chat_id, message_id FROM sent_messages WHERE lead_id = ?",
            (lead_id,),
        ).fetchall()
        return [(str(r["chat_id"]), int(r["message_id"])) for r in rows]

    def close(self) -> None:
        self.conn.close()

    def list_leads(self, limit: int = 100) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM leads ORDER BY id DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [dict(r) for r in rows]
