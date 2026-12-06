"""Schema shared by LeadScanner.py and bot_manager.py.

Both processes call init_schema on the same database, so every statement
here must stay idempotent (IF NOT EXISTS / IF EXISTS).
"""


def init_schema(conn):
    """Idempotent schema setup. Runs inside the caller's connection."""
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id SERIAL PRIMARY KEY,
                date TEXT,
                title TEXT,
                link TEXT,
                ai_score INTEGER,
                chat_id TEXT,
                CONSTRAINT leads_link_chat_id_key UNIQUE (link, chat_id)
            );
            """
        )
        # One-time cleanup of the legacy single-column constraint (no CASCADE needed).
        cur.execute("ALTER TABLE leads DROP CONSTRAINT IF EXISTS leads_link_key;")
        # found_at = when the scanner saved the lead. Two separate statements on purpose:
        # adding the column WITH a default would stamp today's time on all old rows.
        # This way old rows stay NULL (unknown) and only new rows get now().
        cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS found_at TIMESTAMPTZ;")
        cur.execute("ALTER TABLE leads ALTER COLUMN found_at SET DEFAULT now();")
        # published_at = when the job was posted, taken from the feed (unlike found_at).
        # No default: only the feed knows this date, so the scanner supplies it.
        cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS published_at TIMESTAMPTZ;")
        # Legacy column that was always written as 0; ai_score is the real score.
        cur.execute("ALTER TABLE leads DROP COLUMN IF EXISTS score;")

        # Mirrors the Supabase table; bot_manager.py's ON CONFLICT relies on UNIQUE (word, chat_id).
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS keywords (
                id SERIAL PRIMARY KEY,
                word TEXT,
                category TEXT,
                chat_id TEXT,
                UNIQUE (word, chat_id)
            );
            """
        )
    conn.commit()
