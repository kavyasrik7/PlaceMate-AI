"""SQLite schema and connection management for PlaceMate AI."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from backend.config import DB_PATH

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL UNIQUE,
    raw_name TEXT NOT NULL,
    min_cgpa REAL NOT NULL,
    max_backlogs INTEGER NOT NULL,
    package_lpa REAL NOT NULL,
    bond_years INTEGER NOT NULL,
    key_topics TEXT NOT NULL,
    tech_focus TEXT NOT NULL,
    source_section TEXT NOT NULL,
    source_page INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS interview_experiences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    technical_focus TEXT NOT NULL,
    round_number INTEGER NOT NULL,
    round_name TEXT NOT NULL,
    details TEXT NOT NULL,
    tip TEXT NOT NULL,
    content_hash TEXT NOT NULL UNIQUE,
    source_section TEXT NOT NULL,
    source_page INTEGER NOT NULL,
    FOREIGN KEY (company) REFERENCES companies(company) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS hiring_distribution (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL UNIQUE,
    sde INTEGER NOT NULL,
    analyst INTEGER NOT NULL,
    officer INTEGER NOT NULL,
    intern INTEGER NOT NULL,
    total INTEGER NOT NULL,
    has_chart INTEGER NOT NULL DEFAULT 0,
    chart_page INTEGER,
    table_page INTEGER NOT NULL,
    FOREIGN KEY (company) REFERENCES companies(company) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS placement_trends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    year INTEGER NOT NULL,
    package_lpa REAL NOT NULL,
    trend_label TEXT NOT NULL,
    source_page INTEGER NOT NULL,
    UNIQUE (company, year),
    FOREIGN KEY (company) REFERENCES companies(company) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS conflicting_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL UNIQUE,
    cgpa_official REAL NOT NULL,
    cgpa_portal REAL NOT NULL,
    package_official REAL NOT NULL,
    package_portal REAL NOT NULL,
    conflict_scope TEXT NOT NULL,
    source_page INTEGER NOT NULL,
    FOREIGN KEY (company) REFERENCES companies(company) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS overall_statistics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL UNIQUE,
    avg_package REAL NOT NULL,
    max_offers INTEGER NOT NULL,
    min_offers INTEGER NOT NULL,
    avg_cgpa_cutoff REAL NOT NULL,
    bond_free INTEGER NOT NULL,
    source_page INTEGER NOT NULL,
    FOREIGN KEY (company) REFERENCES companies(company) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL UNIQUE,
    section TEXT NOT NULL,
    company TEXT,
    year INTEGER,
    round_number INTEGER,
    chart_type TEXT,
    source TEXT NOT NULL DEFAULT 'official',
    conflict INTEGER NOT NULL DEFAULT 0,
    page INTEGER NOT NULL,
    token_estimate INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_timestamp TEXT NOT NULL,
    source_mode TEXT NOT NULL,
    companies_count INTEGER NOT NULL,
    interview_rounds_raw INTEGER NOT NULL,
    interview_rounds_deduped INTEGER NOT NULL,
    hiring_rows_count INTEGER NOT NULL,
    trend_rows_count INTEGER NOT NULL,
    conflict_rows_count INTEGER NOT NULL,
    stats_rows_count INTEGER NOT NULL,
    chunks_count INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_companies_cgpa_backlogs ON companies(min_cgpa, max_backlogs);
CREATE INDEX IF NOT EXISTS idx_companies_tech ON companies(tech_focus);
CREATE INDEX IF NOT EXISTS idx_trends_company_year ON placement_trends(company, year);
CREATE INDEX IF NOT EXISTS idx_chunks_section_company ON chunks(section, company);
"""


def get_connection(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with row factory and foreign keys enabled."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path | str = DB_PATH, reset: bool = False) -> sqlite3.Connection:
    """Initialize SQLite tables, optionally resetting existing data."""
    path = Path(db_path)
    if reset and path.exists():
        path.unlink()
    conn = get_connection(path)
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn
