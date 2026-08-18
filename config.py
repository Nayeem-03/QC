# config.py
# ─────────────────────────────────────────────────────────────────────────
# EDIT ONLY THIS FILE. All other files import from here.
# ─────────────────────────────────────────────────────────────────────────
IBM_TOKEN = "PCrU-Aq0cVe8qKtcab16O4bgjuXC8RAlsyrzvNhsrd6D"
IBM_CHANNEL = "ibm_quantum_platform"   # try "ibm_cloud" if this fails

# These get filled automatically by setup_check.py
# You can also set them manually if you know your device names
DEVICE_A = "ibm_marrakesh"
DEVICE_B = "ibm_kingston"
SHOTS = 1024
JOB_TIMEOUT_HOURS = 4
BURNIN_THRESHOLD = 20   # switch to rolling min/max after this many valid runs per device
COLLECTION_INTERVAL_HOURS = 3
DB_PATH = "quantum_noise.db"
