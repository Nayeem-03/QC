# collector.py
import json
import time
from datetime import datetime, timezone
from qiskit_ibm_runtime import QiskitRuntimeService
from qiskit import transpile
import config
from circuits import (build_bell, build_ghz, build_clifford,
                      BELL_IDEAL, GHZ_IDEAL, load_clifford_ideal, compute_tvd)
from database import insert_run, get_last_run, count_valid_runs
from device_stats import get_device_stats, get_per_qubit_stats
from qubit_tracker import update_qubit_stability

# ── CALIBRATION EVENT DETECTION ──────────────────────────────────────────
def detect_calibration(device_id, current_error):
    """
    Infer IBM calibration from consecutive error rate readings.
    If error rate dropped by more than 15%, IBM likely just calibrated.
    Returns: (calibration_event: bool, calibration_time: str, mins_since: float)
    """
    last = get_last_run(device_id)
    now  = datetime.now(timezone.utc)
    
    # First ever run — seed as calibration event
    if last is None:
        return True, now.isoformat(), 0.0
        
    prev_error, prev_calib_time, _ = last
    
    # Detect calibration: error dropped by more than 15%
    calib_event = False
    if prev_error and current_error and prev_error > 0:
        drop_pct = (prev_error - current_error) / prev_error
        if drop_pct > 0.15:
            calib_event = True
            
    if calib_event:
        return True, now.isoformat(), 0.0
        
    # Compute minutes since last calibration
    mins_since = 0.0
    if prev_calib_time:
        try:
            prev_dt = datetime.fromisoformat(prev_calib_time)
            if prev_dt.tzinfo is None:
                prev_dt = prev_dt.replace(tzinfo=timezone.utc)
            mins_since = (now - prev_dt).total_seconds() / 60.0
        except Exception:
            mins_since = 0.0
            
    return False, prev_calib_time, mins_since

# ── BAD RUN DETECTION ────────────────────────────────────────────────────
def check_quality(circuit_type, tvd):
    """
    Flag runs where TVD is implausibly high as suspect.
    Bell and GHZ ideal outputs are exactly 50/50 — TVD > 0.45 means
    almost all shots landed on one state — likely a hardware fault.
    """
    if circuit_type in ["Bell", "GHZ"] and tvd is not None and tvd > 0.45:
        return "suspect"
    return "ok"

# ── JOB STATUS CHECK (handles both old and new Qiskit versions) ──────────
def get_status_name(job):
    """Return job status as a string regardless of Qiskit version."""
    try:
        status = job.status()
        # Newer versions return a string directly
        if isinstance(status, str):
            return status.upper()
        # Older versions return a JobStatus enum with .name
        return status.name.upper()
    except Exception:
        return "UNKNOWN"

# ── EXTRACT COUNTS FROM RESULTS (handles SamplerV1 and SamplerV2) ────────
def extract_counts(result, num_qubits):
    """
    Extract counts as a dict {"00": 512, "11": 512} from job result.
    Handles SamplerV2 (PubResult) and SamplerV1 (SamplerResult) formats.
    """
    # Try SamplerV2 Format (PrimitiveResult containing PubResult)
    try:
        pub_result = result[0]
        data = pub_result.data
        for attr_name in dir(data):
            if attr_name.startswith("_"):
                continue
            try:
                register = getattr(data, attr_name)
                counts = register.get_counts()
                if isinstance(counts, dict) and len(counts) > 0:
                    return {str(k): int(v) for k, v in counts.items()}
            except Exception:
                continue
    except Exception:
        pass

    # Try SamplerV1 Format (SamplerResult)
    try:
        quasi_dist = result.quasi_dists[0]
        counts = {}
        for val, prob in quasi_dist.items():
            bitstr = format(val, f"0{num_qubits}b")
            bitstr_reversed = bitstr[::-1]
            counts[bitstr_reversed] = int(round(prob * config.SHOTS))
        return counts
    except Exception as e:
        raise ValueError(f"Could not extract counts from job result: {e}")

# ── SUBMIT ONE CIRCUIT AND WAIT ───────────────────────────────────────────
def submit_and_collect(service, device_name, circuit, ideal_probs):
    """
    Submit one circuit to IBM and wait for it to complete.
    Timeout: config.JOB_TIMEOUT_HOURS (default 4 hours).
    Returns {"counts": dict, "tvd": float} on success, or None on timeout/error.
    """
    backend = service.backend(device_name)
    
    # Transpile the circuit
    try:
        from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
        pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
        isa_circuit = pm.run(circuit)
    except ImportError:
        isa_circuit = transpile(circuit, backend, optimization_level=1)
        
    # Initialize Sampler (V2 with fallback to V1)
    try:
        from qiskit_ibm_runtime import SamplerV2 as Sampler
        sampler = Sampler(mode=backend)
        job = sampler.run([isa_circuit], shots=config.SHOTS)
    except ImportError:
        from qiskit_ibm_runtime import Sampler
        sampler = Sampler(backend=backend)
        job = sampler.run([isa_circuit], shots=config.SHOTS)
        
    print(f"    Submitted. Job ID: {job.job_id()}")
    
    deadline = time.time() + config.JOB_TIMEOUT_HOURS * 3600
    while time.time() < deadline:
        status = get_status_name(job)
        if status == "DONE":
            break
        if status in ["ERROR", "CANCELLED", "FAILED"]:
            print(f"    Job ended with status: {status}")
            return None
        print(f"    Job status: {status} — checking again in 10 min...")
        time.sleep(600)
    else:
        print("    Job timed out after 4 hours. Cancelling.")
        try:
            job.cancel()
        except Exception:
            pass
        return None
        
    result = job.result()
    counts = extract_counts(result, circuit.num_qubits)
    tvd = compute_tvd(counts, ideal_probs, config.SHOTS)
    return {"counts": counts, "tvd": tvd}

# ── ONE FULL COLLECTION CYCLE FOR ONE DEVICE ─────────────────────────────
def run_collection_cycle(service, device_name):
    """
    Submit all 6 circuits to one device and write results to the database.
    Called by the scheduler every 3 hours.
    """
    print(f"  [{device_name}] Starting collection cycle...")
    backend  = service.backend(device_name)
    stats    = get_device_stats(backend, verbose=True)
    curr_err = stats.get("mean_qubit_error")
    
    # O2: Per-qubit stability tracking — fetch and store QSS for all qubits
    cycle_ts = datetime.now(timezone.utc).isoformat()
    try:
        per_qubit = get_per_qubit_stats(backend, verbose=True)
        update_qubit_stability(device_name, per_qubit, timestamp=cycle_ts)
    except Exception as e:
        print(f"  [{device_name}] QSS update failed (non-fatal): {e}")
        
    circuits_to_run = [
        ("Bell",     None, build_bell(),         BELL_IDEAL),
        ("GHZ",      None, build_ghz(),          GHZ_IDEAL),
        ("Clifford",  5,   build_clifford(5),    load_clifford_ideal(5)),
        ("Clifford",  8,   build_clifford(8),    load_clifford_ideal(8)),
        ("Clifford", 10,   build_clifford(10),   load_clifford_ideal(10)),
        ("Clifford", 15,   build_clifford(15),   load_clifford_ideal(15)),
    ]
    
    for circuit_type, depth, circuit, ideal_probs in circuits_to_run:
        label = f"{circuit_type}" + (f" depth={depth}" if depth else "")
        print(f"  [{device_name}] Submitting {label}...")
        result = submit_and_collect(service, device_name, circuit, ideal_probs)
        
        if result is None:
            status     = "timeout"
            tvd        = None
            counts_str = "{}"
        else:
            status     = "completed"
            tvd        = result["tvd"]
            counts_str = json.dumps(result["counts"])
            
        calib_event, calib_time, mins_since = detect_calibration(device_name, curr_err)
        quality     = check_quality(circuit_type, tvd)
        valid_count = count_valid_runs(device_name)
        burn_in     = 1 if valid_count < config.BURNIN_THRESHOLD else 0
        
        insert_run({
            "timestamp":         datetime.now(timezone.utc).isoformat(),
            "device_id":         device_name,
            "circuit_type":      circuit_type,
            "circuit_depth":     depth,
            "shots":             config.SHOTS,
            "raw_counts":        counts_str,
            "tvd":               tvd,
            "calibration_time":  calib_time,
            "mins_since_calib":  mins_since,
            "mean_qubit_error":  curr_err,
            "qubit_t1_avg":      stats.get("t1_avg"),
            "qubit_t2_avg":      stats.get("t2_avg"),
            "quality_flag":      quality,
            "calibration_event": 1 if calib_event else 0,
            "status":            status,
            "burn_in":           burn_in,
        })
        tvd_str = f"{tvd:.4f}" if tvd is not None else "N/A"
        print(f"  [{device_name}] Saved: {label} | TVD={tvd_str} | {quality} | calib={calib_event}")
        
    print(f"  [{device_name}] Cycle complete.")

if __name__ == "__main__":
    print("=== Manual test: one collection cycle on DEVICE_A ===")
    print("This will take 1-6 hours due to IBM queue times.")
    print("Start the scheduler (Step 8) in a separate terminal while this runs.")
    try:
        service = QiskitRuntimeService(channel=config.IBM_CHANNEL, token=config.IBM_TOKEN)
        if not config.DEVICE_A:
            print("DEVICE_A is empty in config.py. Please run setup_check.py first.")
        else:
            run_collection_cycle(service, config.DEVICE_A)
            print("\nDone. Check quantum_noise.db.")
    except Exception as e:
        print(f"Test skipped or failed: {e}")
        print("Note: If the IBM Quantum token in config.py is not valid, this test is expected to fail.")
