# setup_check.py
from qiskit_ibm_runtime import QiskitRuntimeService
import config

print("Connecting to IBM Quantum...")
try:
    service = QiskitRuntimeService(
        channel=config.IBM_CHANNEL,
        token=config.IBM_TOKEN
    )
    print("Connection OK")
except Exception as e:
    print(f"Error connecting to IBM Quantum: {e}")
    print("Please make sure you have pasted your valid IBM Quantum token in config.py")
    exit(1)

# Get all available real (non-simulator) backends with >= 3 qubits
try:
    backends = service.backends(
        filters=lambda b: (
            not b.configuration().simulator
            and b.configuration().n_qubits >= 3
            and b.status().operational
        )
    )
except Exception:
    # Newer Qiskit versions use different filter API
    try:
        backends = [b for b in service.backends()
                    if not getattr(b.configuration(),"simulator",True)
                    and b.configuration().n_qubits >= 3
                    and b.status().operational]
    except Exception as e:
        print(f"Error fetching backends: {e}")
        exit(1)

# Sort by queue depth (least busy first)
try:
    backends_sorted = sorted(backends, key=lambda b: b.status().pending_jobs)
except Exception as e:
    print(f"Error sorting backends: {e}")
    backends_sorted = backends

print("\nAvailable backends (least busy first):")
for b in backends_sorted[:8]:
    try:
        pending = b.status().pending_jobs
    except Exception:
        pending = "unknown"
    print(f"  {b.name}: {pending} jobs pending")

if len(backends_sorted) < 2:
    print("ERROR: fewer than 2 backends available. Check your account.")
    exit(1)

device_a = backends_sorted[0].name
device_b = backends_sorted[1].name
print(f"\nSelected:")
print(f"  DEVICE_A = {device_a}")
print(f"  DEVICE_B = {device_b}")

# Write device names back into config.py automatically
with open("config.py", "r") as f:
    content = f.read()

content = content.replace('DEVICE_A = ""', f'DEVICE_A = "{device_a}"')
content = content.replace('DEVICE_B = ""', f'DEVICE_B = "{device_b}"')

with open("config.py", "w") as f:
    f.write(content)

print("\nDevice names written to config.py")
print("Setup complete. Proceed to circuits.py")
