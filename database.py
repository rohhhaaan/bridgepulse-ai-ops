import sqlite3
from datetime import datetime, timezone

DB_PATH = "aiops_incidents.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_code TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            host_os TEXT NOT NULL,
            severity TEXT NOT NULL,
            category TEXT NOT NULL,
            symptom TEXT NOT NULL,
            root_cause TEXT NOT NULL,
            remediation_action TEXT NOT NULL,
            status TEXT NOT NULL,
            mttr_seconds REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def log_incident(incident_code, host_os, severity, category, symptom, root_cause, remediation_action, status, mttr_seconds):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    cursor.execute("""
        INSERT INTO incidents (
            incident_code, timestamp, host_os, severity, category,
            symptom, root_cause, remediation_action, status, mttr_seconds
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (incident_code, ts, host_os, severity, category, symptom, root_cause, remediation_action, status, mttr_seconds))
    conn.commit()
    conn.close()

def get_recent_incidents(limit=15):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM incidents ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_sla_metrics():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*), AVG(mttr_seconds) FROM incidents WHERE status = 'AUTO-RESOLVED'")
    resolved_count, avg_mttr = cursor.fetchone()
    cursor.execute("SELECT COUNT(*) FROM incidents")
    total_count = cursor.fetchone()[0]
    conn.close()
    return {
        "total_incidents": total_count or 0,
        "auto_resolved": resolved_count or 0,
        "avg_mttr_seconds": round(avg_mttr or 0.0, 2),
        "automation_rate": round((resolved_count / total_count * 100), 1) if total_count else 100.0
    }