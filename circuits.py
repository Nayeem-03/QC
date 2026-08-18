# circuits.py
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
import json, numpy as np

# ── CIRCUIT 1: Bell State (2 qubits) ─────────────────────────────────────
def build_bell():
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    return qc
BELL_IDEAL = {"00": 0.5, "11": 0.5}

# ── CIRCUIT 2: GHZ State (3 qubits) ──────────────────────────────────────
def build_ghz():
    qc = QuantumCircuit(3, 3)
    qc.h(0)
    qc.cx(0, 1)
    qc.cx(0, 2)
    qc.measure([0, 1, 2], [0, 1, 2])
    return qc
GHZ_IDEAL = {"000": 0.5, "111": 0.5}

# ── CIRCUIT 3: Parameterized Clifford (3 qubits, variable depth) ─────────
def build_clifford(depth):
    n_qubits = 3
    qc = QuantumCircuit(n_qubits, n_qubits)
    for layer in range(depth):
        for q in range(n_qubits):
            qc.h(q)
        if layer % 2 == 0:
            for q in range(n_qubits):
                qc.s(q)
        for q in range(n_qubits - 1):
            qc.cx(q, q + 1)
    qc.measure(range(n_qubits), range(n_qubits))
    return qc

# ── GENERATE CLIFFORD IDEAL OUTPUTS (run ONCE during setup) ──────────────
def generate_clifford_ideals():
    simulator = AerSimulator(method="statevector")
    for depth in [5, 8, 10, 15]:
        qc = build_clifford(depth)
        # Remove measurements — statevector needs unitary circuit
        qc_sv = qc.remove_final_measurements(inplace=False)
        qc_sv.save_statevector()
        compiled = transpile(qc_sv, simulator)
        result = simulator.run(compiled).result()
        sv = result.get_statevector()
        # Convert statevector to probability dict
        probs = {}
        for i, amp in enumerate(sv):
            prob = float(abs(amp) ** 2)
            if prob > 1e-10:
                # Qiskit bit ordering: reverse the binary string
                key = format(i, f"0{qc.num_qubits}b")[::-1]
                probs[key] = prob
        filename = f"ideal_clifford_depth{depth}.json"
        with open(filename, "w") as f:
            json.dump(probs, f, indent=2)
        print(f"  Saved {filename}  ({len(probs)} states, sum={sum(probs.values()):.4f})")

# ── LOAD CLIFFORD IDEAL ───────────────────────────────────────────────────
def load_clifford_ideal(depth):
    """Load the saved ideal distribution for a Clifford circuit at given depth."""
    with open(f"ideal_clifford_depth{depth}.json") as f:
        return json.load(f)

# ── TVD COMPUTATION ──────────────────────────────────────────────────────
def compute_tvd(actual_counts, ideal_probs, shots):
    """
    Total Variation Distance between actual measurement counts and ideal probabilities.
    actual_counts : dict  e.g. {"00": 512, "11": 512}
    ideal_probs   : dict  e.g. {"00": 0.5, "11": 0.5}
    shots         : int   total number of shots (e.g. 1024)
    Returns float in [0, 1]. 0 = perfect match. 1 = completely wrong.
    """
    all_keys = set(actual_counts.keys()) | set(ideal_probs.keys())
    tvd = 0.0
    for key in all_keys:
        p_actual = actual_counts.get(key, 0) / shots
        p_ideal  = ideal_probs.get(key, 0.0)
        tvd += abs(p_actual - p_ideal)
    return tvd / 2.0

if __name__ == "__main__":
    print("Generating Clifford ideal outputs...")
    generate_clifford_ideals()
    print("\nAll four JSON files created.")
    print("\nVerifying Bell circuit:")
    try:
        print(build_bell().draw())
    except UnicodeEncodeError:
        print(str(build_bell().draw()).encode('ascii', errors='replace').decode('ascii'))
    print("\nVerifying GHZ circuit:")
    try:
        print(build_ghz().draw())
    except UnicodeEncodeError:
        print(str(build_ghz().draw()).encode('ascii', errors='replace').decode('ascii'))
    print("\ncircuits.py ready.")
