import sqlite3
import os
from pathlib import Path

DB_PATH = os.getenv("DB_PATH", "log_analyzer.db")

SCHEMA = """
-- Core Pragmas
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;
PRAGMA user_version = 1;

-- Table: ingestion_runs
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT NOT NULL,
    entries_parsed INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: log_entries
CREATE TABLE IF NOT EXISTS log_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    source_ip TEXT,
    timestamp DATETIME NOT NULL,
    level TEXT CHECK(level IN ('DEBUG', 'INFO', 'WARN', 'ERROR', 'CRITICAL', 'NONE')),
    method TEXT,
    path TEXT,
    status_code INTEGER,
    message TEXT,
    raw_log TEXT NOT NULL,
    format_type TEXT CHECK(format_type IN ('APACHE', 'NGINX', 'APP')),
    FOREIGN KEY(run_id) REFERENCES ingestion_runs(id) ON DELETE CASCADE
);

-- Table: alert_rules
CREATE TABLE IF NOT EXISTS alert_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    condition_type TEXT CHECK(condition_type IN ('ERROR_SPIKE', 'IP_FLOOD', 'ENDPOINT_5XX_SPIKE')),
    threshold INTEGER NOT NULL,
    window_mins INTEGER NOT NULL,
    severity TEXT CHECK(severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    cooldown_mins INTEGER DEFAULT 5,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: anomalies
CREATE TABLE IF NOT EXISTS anomalies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id INTEGER,
    run_id INTEGER,
    severity TEXT CHECK(severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    description TEXT NOT NULL,
    detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(rule_id) REFERENCES alert_rules(id) ON DELETE SET NULL,
    FOREIGN KEY(run_id) REFERENCES ingestion_runs(id) ON DELETE CASCADE
);

-- 12 Standard Indexes
CREATE INDEX IF NOT EXISTS idx_logs_run_id ON log_entries(run_id);
CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON log_entries(timestamp);
CREATE INDEX IF NOT EXISTS idx_logs_level ON log_entries(level);
CREATE INDEX IF NOT EXISTS idx_logs_ip ON log_entries(source_ip);
CREATE INDEX IF NOT EXISTS idx_logs_status ON log_entries(status_code);
CREATE INDEX IF NOT EXISTS idx_logs_format ON log_entries(format_type);

CREATE INDEX IF NOT EXISTS idx_runs_timestamp ON ingestion_runs(timestamp);
CREATE INDEX IF NOT EXISTS idx_runs_filename ON ingestion_runs(file_name);

CREATE INDEX IF NOT EXISTS idx_rules_severity ON alert_rules(severity);
CREATE INDEX IF NOT EXISTS idx_rules_type ON alert_rules(condition_type);

CREATE INDEX IF NOT EXISTS idx_anom_severity ON anomalies(severity);
CREATE INDEX IF NOT EXISTS idx_anom_detected ON anomalies(detected_at);

-- FTS5 Virtual Table
CREATE VIRTUAL TABLE IF NOT EXISTS log_entries_fts USING fts5(
    message, raw_log, path, content='log_entries', content_rowid='id'
);

-- FTS5 Sync Triggers
CREATE TRIGGER IF NOT EXISTS trg_logs_ai AFTER INSERT ON log_entries BEGIN
    INSERT INTO log_entries_fts(rowid, message, raw_log, path)
    VALUES (new.id, new.message, new.raw_log, new.path);
END;

CREATE TRIGGER IF NOT EXISTS trg_logs_ad AFTER DELETE ON log_entries BEGIN
    INSERT INTO log_entries_fts(log_entries_fts, rowid, message, raw_log, path)
    VALUES('delete', old.id, old.message, old.raw_log, old.path);
END;

CREATE TRIGGER IF NOT EXISTS trg_logs_au AFTER UPDATE ON log_entries BEGIN
    INSERT INTO log_entries_fts(log_entries_fts, rowid, message, raw_log, path)
    VALUES('delete', old.id, old.message, old.raw_log, old.path);
    INSERT INTO log_entries_fts(rowid, message, raw_log, path)
    VALUES (new.id, new.message, new.raw_log, new.path);
END;

-- Auto-maintenance Trigger for alert_rules
CREATE TRIGGER IF NOT EXISTS trg_rules_updated_at
AFTER UPDATE ON alert_rules
BEGIN
    UPDATE alert_rules SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
"""

def init_db(db_path: str = DB_PATH) -> None:
    """
    Initialize the SQLite database schema idempotently.
    Applies WAL mode, triggers, indexes, and full-text search capabilities.
    """
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.commit()

if __name__ == "__main__":
    init_db()
    print(f"Database successfully initialized at: {DB_PATH}")