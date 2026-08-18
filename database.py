# database.py
import sqlite3
import config

def get_connection():
    return sqlite3.connect(config.DB_PATH)

def create_database():
    """Create the database and tables. Safe to call multiple times."""
    conn = get_connection()
    
    # Table 1: one row per circuit run
    conn.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id              INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp           TEXT    NOT NULL,
            device_id           TEXT    NOT NULL,
            circuit_type        TEXT    NOT NULL,
            circuit_depth       INTEGER,
            shots               INTEGER NOT NULL,
            raw_counts          TEXT    NOT NULL,
            tvd                 REAL,
            calibration_time    TEXT,
            mins_since_calib    REAL,
            mean_qubit_error    REAL,
            qubit_t1_avg        REAL,
            qubit_t2_avg        REAL,
            quality_flag        TEXT    DEFAULT "ok",
            calibration_event   INTEGER DEFAULT 0,
            status              TEXT    DEFAULT "completed",
            burn_in             INTEGER DEFAULT 0,
            dds_hypothesis      REAL,
            dds_learned         REAL
        )
    """)
    
    # Table 2: one row per qubit per collection cycle
    conn.execute("""
        CREATE TABLE IF NOT EXISTS qubit_stability (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp       TEXT    NOT NULL,
            device_id       TEXT    NOT NULL,
            qubit_index     INTEGER NOT NULL,
            gate_error      REAL,
            readout_error   REAL,
            t1_us           REAL,
            t2_us           REAL,
            qss             REAL
        )
    """)
    
    conn.commit()
    conn.close()

# Auto-create on import so collector.py never crashes on missing DB
create_database()

def insert_qubit_stability(rows: list):
    """Insert a list of per-qubit stability rows. Each row is a dict."""
    conn = get_connection()
    conn.executemany("""
        INSERT INTO qubit_stability (
            timestamp, device_id, qubit_index,
            gate_error, readout_error, t1_us, t2_us, qss
        ) VALUES (
            :timestamp, :device_id, :qubit_index,
            :gate_error, :readout_error, :t1_us, :t2_us, :qss
        )
    """, rows)
    conn.commit()
    conn.close()

def get_qubit_rankings(device_id, n=5):
    """
    Return the top-n most stable qubits for a device,
    based on the most recent QSS values.
    Returns list of qubit_index integers, best first.
    """
    conn = get_connection()
    rows = conn.execute("""
        SELECT qubit_index, qss
        FROM qubit_stability
        WHERE device_id = ?
        AND timestamp = (
            SELECT MAX(timestamp) FROM qubit_stability WHERE device_id = ?
        )
        ORDER BY qss DESC
        LIMIT ?
    """, (device_id, device_id, n)).fetchall()
    conn.close()
    return [r[0] for r in rows]

def insert_run(data: dict):
    """Insert one run record. Keys must match column names above."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO runs (
            timestamp, device_id, circuit_type, circuit_depth, shots,
            raw_counts, tvd, calibration_time, mins_since_calib,
            mean_qubit_error, qubit_t1_avg, qubit_t2_avg,
            quality_flag, calibration_event, status, burn_in
        ) VALUES (
            :timestamp, :device_id, :circuit_type, :circuit_depth, :shots,
            :raw_counts, :tvd, :calibration_time, :mins_since_calib,
            :mean_qubit_error, :qubit_t1_avg, :qubit_t2_avg,
            :quality_flag, :calibration_event, :status, :burn_in
        )
    """, data)
    conn.commit()
    conn.close()

def get_last_run(device_id):
    """Return (mean_qubit_error, calibration_time, timestamp) of last completed run."""
    conn = get_connection()
    row = conn.execute("""
        SELECT mean_qubit_error, calibration_time, timestamp
        FROM runs
        WHERE device_id = ? AND status = "completed"
        ORDER BY timestamp DESC LIMIT 1
    """, (device_id,)).fetchone()
    conn.close()
    return row

def count_valid_runs(device_id):
    """Count valid (non-suspect, completed) runs — used for burn-in tracking."""
    conn = get_connection()
    count = conn.execute("""
        SELECT COUNT(*) FROM runs
        WHERE device_id = ? AND quality_flag = "ok" AND status = "completed"
    """, (device_id,)).fetchone()[0]
    conn.close()
    return count

if __name__ == "__main__":
    print(f"Database ready at: {config.DB_PATH}")
