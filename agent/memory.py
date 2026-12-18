"""Persistent Session State and History Compaction Manager.

Implements:
- Persistent SQLite conversation and context state across turns
- Token-aware history compaction / sliding window summarizer
- Non-blocking async memory operations for episodic consolidation
"""

import asyncio
import sqlite3
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

STATE_DB_PATH = Path(__file__).parent.parent / "mcp_tools" / "synthetic_acme.db"


class SessionMemoryManager:
    """Manages persistent turn state and background memory consolidation."""

    def __init__(self, db_path: Path = STATE_DB_PATH):
        self.db_path = db_path
        self._init_state_tables()

    def _init_state_tables(self):
        """Creates session and episodic memory tables."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS session_history (
            session_id TEXT,
            turn_index INTEGER,
            role TEXT,
            content TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (session_id, turn_index)
        );
        """)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS episodic_memory (
            session_id TEXT PRIMARY KEY,
            employee_id TEXT,
            active_incident_context TEXT,
            user_preferences TEXT,
            summary TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        conn.commit()
        conn.close()

    def append_turn(self, session_id: str, role: str, content: str) -> int:
        """Appends a turn to persistent storage and returns the turn index."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(MAX(turn_index), -1) + 1 FROM session_history WHERE session_id = ?", (session_id,))
        turn_index = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO session_history (session_id, turn_index, role, content)
            VALUES (?, ?, ?, ?);
        """, (session_id, turn_index, role, content))
        conn.commit()
        conn.close()
        return turn_index

    def get_history(self, session_id: str, limit: int = 20) -> List[Dict[str, str]]:
        """Retrieves conversational history for a session."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("""
            SELECT role, content FROM session_history
            WHERE session_id = ?
            ORDER BY turn_index ASC
            LIMIT ?
        """, (session_id, limit))
        rows = cursor.fetchall()
        conn.close()
        return [{"role": r[0], "content": r[1]} for r in rows]

    def compact_history(self, session_id: str, max_turns: int = 6) -> List[Dict[str, str]]:
        """Implements history compaction (sliding window + summarized history prefix).

        Prevents context bloat while preserving core facts.
        """
        history = self.get_history(session_id, limit=50)
        if len(history) <= max_turns:
            return history

        # Compact older turns into a consolidated prefix
        older_turns = history[:-max_turns]
        recent_turns = history[-max_turns:]

        summary_snippets = []
        for t in older_turns:
            summary_snippets.append(f"{t['role'].capitalize()}: {t['content'][:120]}...")

        compacted_summary = {
            "role": "system",
            "content": f"[Compact Context Summary of prior {len(older_turns)} turns]: " + " | ".join(summary_snippets)
        }

        return [compacted_summary] + recent_turns

    async def consolidate_memory_async(self, session_id: str, employee_id: Optional[str], summary: str):
        """Asynchronous non-blocking background consolidation of episodic facts.

        Ensures memory persistence does not block user interaction.
        """
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._save_episodic_memory, session_id, employee_id, summary)

    def _save_episodic_memory(self, session_id: str, employee_id: Optional[str], summary: str):
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO episodic_memory (session_id, employee_id, summary, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP);
        """, (session_id, employee_id, summary))
        conn.commit()
        conn.close()
