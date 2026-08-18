# verify.py
# Run this any time to see what is in the database.
import sqlite3
import pandas as pd
import config

conn = sqlite3.connect(config.DB_PATH)
try:
    df = pd.read_sql("SELECT * FROM runs ORDER BY timestamp DESC", conn)
except Exception:
    df = pd.DataFrame()
conn.close()

print(f"=== Database: {config.DB_PATH} ===")
print(f"Total runs logged: {len(df)}")

if len(df) == 0:
    print("No runs in the database yet. IBM jobs may still be in the queue or the scheduler is waiting for token configuration.")
    print("Check scheduler.log or run verify.py again later.")
else:
    print("\n--- Most recent 10 runs ---")
    cols = ["timestamp","device_id","circuit_type","circuit_depth",
            "tvd","quality_flag","calibration_event","status","burn_in"]
    available_cols = [c for c in cols if c in df.columns]
    print(df[available_cols].head(10).to_string(index=False))
    
    print("\n--- Rows by device and status ---")
    if "device_id" in df.columns and "status" in df.columns:
        print(df.groupby(["device_id","status"]).size().to_string())
    
    if "quality_flag" in df.columns and "tvd" in df.columns:
        ok = df[df.quality_flag == "ok"]
        if len(ok) > 0:
            print("\n--- TVD summary (ok runs only) ---")
            print(ok.groupby("circuit_type")["tvd"].describe().to_string())
            
    if "calibration_event" in df.columns:
        calib = df[df.calibration_event == 1]
        print(f"\n--- Calibration events detected: {len(calib)} ---")
        if len(calib) > 0:
            print(calib[["timestamp","device_id","mins_since_calib"]].to_string(index=False))
            
    if "quality_flag" in df.columns:
        suspect = df[df.quality_flag == "suspect"]
        print(f"\n--- Suspect runs: {len(suspect)} out of {len(df)} total ---")

# ── QUBIT STABILITY TABLE ────────────────────────────────────────────────
conn2 = sqlite3.connect(config.DB_PATH)
try:
    qdf = pd.read_sql("SELECT * FROM qubit_stability ORDER BY timestamp DESC", conn2)
except Exception:
    qdf = pd.DataFrame()
conn2.close()

print(f"\n=== Qubit Stability Table ===")
print(f"Total qubit readings logged: {len(qdf)}")
if len(qdf) > 0:
    print("\n--- Most recent QSS rankings ---")
    latest_ts = qdf.timestamp.max()
    latest = qdf[qdf.timestamp == latest_ts]
    for device in latest.device_id.unique():
        d = latest[latest.device_id == device].sort_values("qss", ascending=False)
        print(f"  {device} — top 5 stable qubits:")
        cols_to_print = ["qubit_index","gate_error","t1_us","t2_us","qss"]
        available_qcols = [c for c in cols_to_print if c in d.columns]
        print(d[available_qcols].head(5).to_string(index=False))
