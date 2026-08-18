# qubit_tracker.py
# Computes Qubit Stability Score (QSS) for each qubit after every collection cycle.
# Output stored in the qubit_stability SQLite table.
# Used by the Smart Executor in Phase 4 to select the best qubits.
import numpy as np
from datetime import datetime, timezone
from database import insert_qubit_stability

def compute_qss(gate_error, t1_us, t2_us,
                w_error=0.5, w_t1=0.25, w_t2=0.25):
    """
    Compute Qubit Stability Score for one qubit.
    Formula (from PRD Section F2):
      QSS = w_error * (1 - norm_error) + w_t1 * norm_t1 + w_t2 * norm_t2
    Lower error + higher T1/T2 = higher QSS = more stable.
    Returns float in [0, 1], or None if all inputs are None.
    Reference bounds used for normalisation (typical IBM free-tier ranges):
      gate_error : 0.0 to 0.05  (5% max)
      t1_us      : 0 to 300 µs
      t2_us      : 0 to 300 µs
    """
    scores = []
    if gate_error is not None:
        # Normalise: 0 error = 1.0, 0.05 error = 0.0
        norm_err = max(0.0, min(1.0, gate_error / 0.05))
        scores.append(("error", w_error, 1.0 - norm_err))
    if t1_us is not None:
        # Normalise: 300 µs = 1.0, 0 µs = 0.0
        norm_t1 = max(0.0, min(1.0, t1_us / 300.0))
        scores.append(("t1", w_t1, norm_t1))
    if t2_us is not None:
        norm_t2 = max(0.0, min(1.0, t2_us / 300.0))
        scores.append(("t2", w_t2, norm_t2))
    if not scores:
        return None
    # Reweight to sum to 1 in case some inputs were None
    total_weight = sum(w for _, w, _ in scores)
    qss = sum((w / total_weight) * v for _, w, v in scores)
    return round(float(qss), 4)

def update_qubit_stability(device_id, per_qubit_data, timestamp=None):
    """
    Compute QSS for all qubits and write to qubit_stability table.
    per_qubit_data: list of dicts from get_per_qubit_stats()
      Each dict: { qubit_index, gate_error, readout_error, t1_us, t2_us }
    Called from collector.py once per collection cycle, after get_per_qubit_stats().
    """
    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()
    rows = []
    for q in per_qubit_data:
        qss = compute_qss(
            gate_error=q.get("gate_error"),
            t1_us=q.get("t1_us"),
            t2_us=q.get("t2_us"),
        )
        rows.append({
            "timestamp":     timestamp,
            "device_id":     device_id,
            "qubit_index":   q["qubit_index"],
            "gate_error":    q.get("gate_error"),
            "readout_error": q.get("readout_error"),
            "t1_us":         q.get("t1_us"),
            "t2_us":         q.get("t2_us"),
            "qss":           qss,
        })
    insert_qubit_stability(rows)
    print(f"  [QSS] {device_id}: {len(rows)} qubits updated.")
    # Print top 5 most stable qubits for visibility
    ranked = sorted([r for r in rows if r["qss"] is not None],
                    key=lambda r: r["qss"], reverse=True)
    top_5 = [r["qubit_index"] for r in ranked[:5]]
    print(f"  [QSS] Top 5 stable qubits: {top_5}")

if __name__ == "__main__":
    # Test: compute QSS for some example values
    test_cases = [
        {"qubit_index": 0, "gate_error": 0.001, "readout_error": 0.01, "t1_us": 200, "t2_us": 150},
        {"qubit_index": 1, "gate_error": 0.010, "readout_error": 0.05, "t1_us": 80,  "t2_us": 60},
        {"qubit_index": 2, "gate_error": 0.005, "readout_error": 0.02, "t1_us": 150, "t2_us": 120},
    ]
    print("QSS test:")
    for q in test_cases:
        qss = compute_qss(q["gate_error"], q["t1_us"], q["t2_us"])
        print(f"  Qubit {q['qubit_index']}: gate_error={q['gate_error']}, t1={q['t1_us']}us -> QSS={qss}")
    print("Expected: qubit 0 > qubit 2 > qubit 1 (lower error and higher T1/T2 = higher QSS)")
