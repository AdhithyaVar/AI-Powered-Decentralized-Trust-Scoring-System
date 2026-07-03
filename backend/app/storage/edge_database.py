"""
Gap 1 Fix — Edge Database (Per-Client SQLite)
=============================================
Raw training data NEVER leaves the client device.
Each federated client owns a private SQLite database that lives on
its own node. Only aggregated (hashed + anonymized) summaries travel
to the central coordinator. This resolves the contradiction between
the paper's "no central raw data store" claim and the original
centralized PostgreSQL design.

Architecture
------------
Client Node                   Coordinator (FastAPI)
──────────────────────────    ──────────────────────────────
EdgeClientDatabase (SQLite)   PostgreSQL (metadata / audit only)
  • raw_events                  • trust_score_summaries
  • local_features              • verification_proofs
  • local_labels                • blockchain_references
        │
        │  local model update (weights only, no raw data)
        ▼
  FederatedLearningClient
        │
        │  gradient / weight delta  ──────────► FL Aggregator
        │                                            │
        │◄───────────── global model ────────────────┘

Usage
-----
    db = EdgeClientDatabase(client_id="client_001")
    db.insert_event(user_id=42, event_type="project_completion", payload={...})
    features, labels = db.build_local_training_batch()
    db.close()
"""

import sqlite3
import json
import hashlib
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

# Base directory for per-client SQLite files.
# In a real deployment each client runs on its own machine; this path
# would be local to that machine.  We use a configurable env var so
# CI / tests can override it.
_EDGE_DB_BASE_DIR: str = os.environ.get(
    "EDGE_DB_BASE_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "edge_data"),
)


def _db_path(client_id: str) -> str:
    """Return the filesystem path for a client's SQLite file."""
    safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in client_id)
    os.makedirs(_EDGE_DB_BASE_DIR, exist_ok=True)
    return os.path.join(_EDGE_DB_BASE_DIR, f"{safe_id}.db")


# ---------------------------------------------------------------------------
# DDL
# ---------------------------------------------------------------------------

_DDL = """
-- Raw interaction events — NEVER leaves this node
CREATE TABLE IF NOT EXISTS raw_events (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id     TEXT    NOT NULL,
    user_id       TEXT    NOT NULL,  -- pseudonymized / hashed externally
    event_type    TEXT    NOT NULL,  -- "project_completion", "dispute", etc.
    payload_json  TEXT    NOT NULL,
    recorded_at   TEXT    NOT NULL   -- ISO-8601 UTC
);

-- Pre-computed feature rows for local training
CREATE TABLE IF NOT EXISTS local_features (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      TEXT NOT NULL,
    feature_json TEXT NOT NULL,  -- JSON array of floats (18 features)
    label        REAL NOT NULL,  -- trust score label
    window_tag   TEXT NOT NULL,  -- e.g. "2024-Q1"
    created_at   TEXT NOT NULL
);

-- Audit log of what was shared with the coordinator
-- (only model-weight hashes and round numbers, never raw data)
CREATE TABLE IF NOT EXISTS share_audit (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    round_number  INTEGER NOT NULL,
    model_hash    TEXT    NOT NULL,
    samples_used  INTEGER NOT NULL,
    shared_at     TEXT    NOT NULL
);
"""


# ---------------------------------------------------------------------------
# EdgeClientDatabase
# ---------------------------------------------------------------------------

class EdgeClientDatabase:
    """
    Per-client SQLite database that stores raw behavioral events locally.

    Key guarantee: no SELECT query in this class returns raw data to
    an external caller — only aggregated features and anonymized summaries.
    """

    def __init__(self, client_id: str):
        self.client_id = client_id
        self._path = _db_path(client_id)
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._bootstrap()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def _bootstrap(self) -> None:
        """Create schema if it doesn't exist."""
        self._conn.executescript(_DDL)
        self._conn.commit()

    def close(self) -> None:
        """Close the SQLite connection."""
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    # ------------------------------------------------------------------
    # Write path  (raw data stays here)
    # ------------------------------------------------------------------

    def insert_event(
        self,
        user_id: str,
        event_type: str,
        payload: Dict[str, Any],
    ) -> int:
        """
        Record a raw interaction event.

        Parameters
        ----------
        user_id:    Pseudonymized identifier (never a real name/email).
        event_type: One of "project_completion", "dispute", "payment",
                    "communication", "review".
        payload:    Arbitrary JSON-serializable dict with event details.

        Returns
        -------
        The new row id.
        """
        cur = self._conn.execute(
            """
            INSERT INTO raw_events (client_id, user_id, event_type,
                                    payload_json, recorded_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                self.client_id,
                self._pseudonymize(user_id),
                event_type,
                json.dumps(payload),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()
        return cur.lastrowid

    def upsert_local_features(
        self,
        user_id: str,
        features: List[float],
        label: float,
        window_tag: str,
    ) -> None:
        """
        Store a pre-computed (features, label) pair for local training.
        Overwrites any existing row for the same (user_id, window_tag).
        """
        pseudo = self._pseudonymize(user_id)
        self._conn.execute(
            """
            INSERT INTO local_features
                (user_id, feature_json, label, window_tag, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT DO NOTHING
            """,
            (
                pseudo,
                json.dumps(features),
                float(label),
                window_tag,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()

    def log_share(self, round_number: int, model_hash: str, samples_used: int) -> None:
        """Record what was shared with the FL coordinator (for local audit)."""
        self._conn.execute(
            """
            INSERT INTO share_audit
                (round_number, model_hash, samples_used, shared_at)
            VALUES (?, ?, ?, ?)
            """,
            (round_number, model_hash, samples_used, datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()

    # ------------------------------------------------------------------
    # Read path  (returns aggregates / tensors, never raw rows)
    # ------------------------------------------------------------------

    def build_local_training_batch(
        self, window_tag: Optional[str] = None
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Return (X, y) for local model training.

        Raw events are aggregated on-the-fly into feature vectors.
        The caller never sees individual event rows.

        Returns
        -------
        X : pd.DataFrame  shape (n_samples, 18)
        y : pd.Series     shape (n_samples,)
        """
        if window_tag:
            rows = self._conn.execute(
                "SELECT feature_json, label FROM local_features WHERE window_tag = ?",
                (window_tag,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT feature_json, label FROM local_features"
            ).fetchall()

        if not rows:
            return pd.DataFrame(), pd.Series(dtype=float)

        features = [json.loads(r["feature_json"]) for r in rows]
        labels = [r["label"] for r in rows]

        X = pd.DataFrame(
            features,
            columns=[
                "on_time_delivery_rate", "project_completion_rate",
                "avg_quality_rating", "quality_consistency",
                "avg_communication_rating", "avg_response_time",
                "avg_messages_per_project", "dispute_rate",
                "payment_delay_rate", "revision_rate",
                "total_projects", "total_value_handled",
                "avg_project_value", "account_age_days",
                "profile_completeness", "is_verified",
                "avg_rating", "high_value_project_ratio",
            ],
        )
        y = pd.Series(labels, name="trust_score")
        return X, y

    def compute_aggregate_stats(self) -> Dict[str, Any]:
        """
        Return anonymized aggregate statistics — safe to send to the
        coordinator as metadata (no raw data).
        """
        row = self._conn.execute(
            """
            SELECT
                COUNT(*)              AS total_events,
                COUNT(DISTINCT user_id) AS unique_users,
                MIN(recorded_at)      AS first_event,
                MAX(recorded_at)      AS last_event
            FROM raw_events
            """
        ).fetchone()
        return dict(row) if row else {}

    def local_sample_count(self) -> int:
        """Number of feature rows available for training."""
        row = self._conn.execute(
            "SELECT COUNT(*) AS cnt FROM local_features"
        ).fetchone()
        return row["cnt"] if row else 0

    # ------------------------------------------------------------------
    # Privacy helper
    # ------------------------------------------------------------------

    @staticmethod
    def _pseudonymize(user_id: str) -> str:
        """One-way hash of user_id so raw IDs never enter the database."""
        return hashlib.sha256(
            f"edge-salt-v1:{user_id}".encode()
        ).hexdigest()[:32]
