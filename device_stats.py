# device_stats.py
# Fetches per-device noise statistics with automatic API fallback.
import numpy as np

def get_device_stats(backend, verbose=False):
    """
    Fetch noise stats for a backend.
    Tries backend.properties() first (legacy API).
    Falls back to BackendV2 / backend.target if deprecated.
    Returns dict: { mean_qubit_error, t1_avg, t2_avg }
    All values are float or None if unavailable.
    """
    gate_errors, t1_vals, t2_vals = [], [], []
    # ── PRIMARY METHOD: backend.properties() ─────────────────────────────
    try:
        props = backend.properties()
        if props is None:
            raise ValueError("backend.properties() returned None")
        n = backend.configuration().n_qubits
        for i in range(n):
            try:
                t1 = props.qubit_property(i, "T1")[0]
                t2 = props.qubit_property(i, "T2")[0]
                t1_vals.append(float(t1) * 1e6)   # convert s → µs
                t2_vals.append(float(t2) * 1e6)
            except Exception:
                pass
        for gate in props.gates:
            for param in gate.parameters:
                if param.name == "gate_error":
                    gate_errors.append(float(param.value))
        if verbose:
            print(f"  [Stats] Used backend.properties(). Found {len(gate_errors)} gate errors.")
    # ── FALLBACK METHOD: BackendV2 target ────────────────────────────────
    except Exception as e:
        if verbose:
            print(f"  [Stats] properties() failed: {e}. Trying BackendV2...")
        try:
            target = backend.target
            for op_name, qargs_dict in target.items():
                if not qargs_dict:
                    continue
                for qargs, props in qargs_dict.items():
                    if props is not None and props.error is not None:
                        gate_errors.append(float(props.error))
            n = backend.num_qubits
            for i in range(n):
                try:
                    qp = backend.qubit_properties(i)
                    if qp and qp.t1:
                        t1_vals.append(float(qp.t1) * 1e6)
                    if qp and qp.t2:
                        t2_vals.append(float(qp.t2) * 1e6)
                except Exception:
                    pass
            if verbose:
                print(f"  [Stats] Used BackendV2. Found {len(gate_errors)} gate errors.")
        except Exception as e2:
            if verbose:
                print(f"  [Stats] Both methods failed: {e2}")
    # Device-level averages (used for DDS computation)
    device_stats = {
        "mean_qubit_error": float(np.mean(gate_errors)) if gate_errors else None,
        "t1_avg":           float(np.mean(t1_vals))     if t1_vals    else None,
        "t2_avg":           float(np.mean(t2_vals))     if t2_vals    else None,
    }
    return device_stats

def get_per_qubit_stats(backend, verbose=False):
    """
    Fetch per-qubit gate error, readout error, T1, T2 for all qubits.
    Returns a list of dicts, one per qubit:
      { qubit_index, gate_error, readout_error, t1_us, t2_us }
    Values are None if unavailable.
    """
    per_qubit = []
    # ── PRIMARY ───────────────────────────────────────────────────────────
    try:
        props = backend.properties()
        if props is None:
            raise ValueError("properties() returned None")
        n = backend.configuration().n_qubits
        for i in range(n):
            try:
                t1 = props.qubit_property(i, "T1")[0]
                t2 = props.qubit_property(i, "T2")[0]
                re = props.readout_error(i)
                # Get single-qubit gate error if available, else None
                ge = None
                for gate in props.gates:
                    if len(gate.qubits) == 1 and gate.qubits[0] == i:
                        for p in gate.parameters:
                            if p.name == "gate_error":
                                ge = float(p.value)
                                break
                    if ge is not None:
                        break
                per_qubit.append({
                    "qubit_index":   i,
                    "gate_error":    float(ge) if ge is not None else None,
                    "readout_error": float(re) if re is not None else None,
                    "t1_us":         float(t1) * 1e6 if t1 else None,
                    "t2_us":         float(t2) * 1e6 if t2 else None,
                })
            except Exception:
                per_qubit.append({"qubit_index": i, "gate_error": None,
                                  "readout_error": None, "t1_us": None, "t2_us": None})
        if verbose:
            print(f"  [PerQubit] Got data for {len(per_qubit)} qubits via properties()")
        return per_qubit
    # ── FALLBACK ──────────────────────────────────────────────────────────
    except Exception as e:
        if verbose:
            print(f"  [PerQubit] properties() failed: {e}. Using BackendV2...")
        try:
            n = backend.num_qubits
            for i in range(n):
                ge, re, t1, t2 = None, None, None, None
                try:
                    qp = backend.qubit_properties(i)
                    if qp:
                        t1 = float(qp.t1) * 1e6 if qp.t1 else None
                        t2 = float(qp.t2) * 1e6 if qp.t2 else None
                except Exception:
                    pass
                try:
                    target = backend.target
                    for op_name, qargs_dict in target.items():
                        if not qargs_dict: continue
                        for qargs, props in qargs_dict.items():
                            if qargs == (i,) and props and props.error:
                                ge = float(props.error)
                                break
                except Exception:
                    pass
                per_qubit.append({"qubit_index": i, "gate_error": ge,
                                  "readout_error": re, "t1_us": t1, "t2_us": t2})
            if verbose:
                print(f"  [PerQubit] Got data for {len(per_qubit)} qubits via BackendV2")
        except Exception as e2:
            if verbose:
                print(f"  [PerQubit] Both methods failed: {e2}")
        return per_qubit

if __name__ == "__main__":
    import config
    from qiskit_ibm_runtime import QiskitRuntimeService
    try:
        service = QiskitRuntimeService(channel=config.IBM_CHANNEL, token=config.IBM_TOKEN)
        if not config.DEVICE_A:
            print("DEVICE_A is empty in config.py. Please run setup_check.py first.")
        else:
            backend = service.backend(config.DEVICE_A)
            print(f"Testing get_device_stats() on {config.DEVICE_A}...")
            stats = get_device_stats(backend, verbose=True)
            print(f"Device stats: {stats}")
            print(f"\nTesting get_per_qubit_stats()...")
            pq = get_per_qubit_stats(backend, verbose=True)
            print(f"Per-qubit data ({len(pq)} qubits):")
            for q in pq[:5]:
                print(f"  {q}")
            assert stats["mean_qubit_error"] is not None, "ERROR: Could not get error rate"
            print("device_stats.py OK")
    except Exception as e:
        print(f"Test skipped or failed: {e}")
        print("Note: If the IBM Quantum token in config.py is not valid, this test is expected to fail.")
