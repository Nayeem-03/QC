# scheduler.py
import schedule
import time
import logging
from datetime import datetime
from qiskit_ibm_runtime import QiskitRuntimeService
import config
from collector import run_collection_cycle

# ── LOGGING ──────────────────────────────────────────────────────────────
logging.basicConfig(
    filename="scheduler.log",
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

def log(msg):
    print(msg)
    logging.info(msg)

# ── IBM CONNECTION ───────────────────────────────────────────────────────
log("Connecting to IBM Quantum...")
try:
    if config.IBM_TOKEN == "PASTE_YOUR_IBM_TOKEN_HERE" or not config.IBM_TOKEN:
        raise ValueError("IBM token is placeholder or empty.")
    service = QiskitRuntimeService(channel=config.IBM_CHANNEL, token=config.IBM_TOKEN)
    log(f"Connected. Devices: {config.DEVICE_A} and {config.DEVICE_B}")
except Exception as e:
    log(f"Connection failed: {e}")
    log("Scheduler will NOT be able to run jobs. Please put a valid token in config.py and run setup_check.py.")
    service = None

# ── COLLECTION FUNCTION ──────────────────────────────────────────────────
def collect_all():
    """Run one collection cycle on both devices. Called every 3 hours."""
    log(f"\n[{datetime.now()}] ===== Starting collection cycle =====")
    if service is None:
        log("No valid IBM connection. Skipping collection cycle.")
        return
    if not config.DEVICE_A or not config.DEVICE_B:
        log("DEVICE_A or DEVICE_B is empty. Run setup_check.py first.")
        return
    try:
        run_collection_cycle(service, config.DEVICE_A)
    except Exception as e:
        log(f"ERROR on DEVICE_A: {e}")
    try:
        run_collection_cycle(service, config.DEVICE_B)
    except Exception as e:
        log(f"ERROR on DEVICE_B: {e}")
    log(f"[{datetime.now()}] ===== Cycle complete =====")

# ── RUN ONCE IMMEDIATELY, THEN EVERY 3 HOURS ─────────────────────────────
if service is not None and config.DEVICE_A and config.DEVICE_B:
    collect_all()   # run immediately when started
    schedule.every(config.COLLECTION_INTERVAL_HOURS).hours.do(collect_all)
    log(f"Scheduler running. Next cycle in {config.COLLECTION_INTERVAL_HOURS} hours.")
    log("Press Ctrl+C to stop. All output also written to scheduler.log.")
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)   # check every minute whether a scheduled job is due
    except KeyboardInterrupt:
        log("Scheduler stopped manually.")
else:
    log("Scheduler is in waiting state. Put a valid token in config.py and run setup_check.py to activate.")
