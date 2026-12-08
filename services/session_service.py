import json


class SqlSession:
    """One conversation, held by the caller's SQL transaction."""

    def __init__(self, cursor, phone, ttl_seconds):
        self.cursor = cursor
        self.phone = phone
        self.ttl_seconds = ttl_seconds
        self.pending_id = None

    def load(self):
        # The phone key remains locked until commit, even before the first prompt.
        row = self.cursor.execute(
            """
            SELECT pending_id, pending_json,
                   CASE WHEN expires_at > SYSUTCDATETIME() THEN 1 ELSE 0 END
            FROM dbo.BotSessions WITH (UPDLOCK, HOLDLOCK) WHERE phone_number = ?
            """,
            self.phone,
        ).fetchone()
        if row is None:
            return None
        self.pending_id = row[0]
        if not row[2]:
            self.clear()
            return None
        return json.loads(row[1])

    def save(self, pending):
        data = json.dumps(pending)
        if self.pending_id is None:
            self.cursor.execute(
                """
                INSERT INTO dbo.BotSessions (phone_number, pending_json, expires_at)
                VALUES (?, ?, DATEADD(second, ?, SYSUTCDATETIME()))
                """,
                self.phone, data, self.ttl_seconds,
            )
        else:
            self.cursor.execute(
                """
                UPDATE dbo.BotSessions
                SET pending_json = ?, expires_at = DATEADD(second, ?, SYSUTCDATETIME())
                WHERE phone_number = ? AND pending_id = ?
                """,
                data, self.ttl_seconds, self.phone, self.pending_id,
            )

    def clear(self):
        if self.pending_id is not None:
            self.cursor.execute(
                "DELETE FROM dbo.BotSessions WHERE phone_number = ? AND pending_id = ?",
                self.phone, self.pending_id,
            )
            self.pending_id = None
