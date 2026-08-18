## Project: Tracking Quantum Device Noise Over Time and Using It to Run Better Experiments on IBM Quantum Hardware

---

## 1. What Is This Project?

Quantum computers make a lot of errors. These errors come from "noise" — small physical disturbances inside the hardware caused by things like tiny temperature shifts and electromagnetic interference. The important thing to understand is that this noise is not constant. It goes up and down throughout the day. It tends to spike before IBM resets the device, and it drops to its lowest point right after IBM tunes the device (called calibration).

The problem today is simple: when someone submits a quantum job, they just hit run and hope for the best. They have no idea whether the device is in a good state or a bad state at that moment. If it's in a bad state, the results will be wrong — and there is no easy way to know why.

This project builds a system that fixes that. Here is what it does, step by step:

1. Runs fixed test circuits on two real IBM quantum devices every few hours, automatically, for several weeks
2. Tracks how noisy each device is — not just as a whole, but qubit by qubit
3. Calculates a single number called the **Device Drift Score (DDS)** at each point in time — think of it like a health percentage for the device (0 = very healthy, 1 = very noisy)
4. Trains a machine learning model to predict when the device will be in a good state next
5. Builds a "smart executor" that waits for a predicted good window, picks the most reliable qubits, and then submits the job
6. Runs a controlled experiment to check whether this approach actually gives better results than submitting randomly

**Why does this matter?** Any student or researcher running experiments on IBM's free quantum hardware can use this system to get more reliable results — without changing their code, without paying for better hardware, and without any extra cost.

---

## 2. Key Terms You Need to Know

Read this table before anything else. These terms appear throughout the project.

| Term | Plain explanation |
|---|---|
| Qubit | The basic unit of a quantum computer. Like a regular bit (0 or 1) but with quantum properties |
| Gate | A single operation applied to a qubit — like an instruction in a regular program |
| Circuit | A sequence of gates — this is your quantum program |
| Noise | Physical errors that make qubits behave incorrectly |
| Fidelity | How close the actual output is to the correct output. Higher fidelity = better result |
| TVD (Total Variation Distance) | A number between 0 and 1 that measures how wrong the output is. 0 means perfect, 1 means completely wrong |
| Calibration | IBM periodically resets and tunes their devices to reduce noise. This happens roughly every few hours |
| T1 | How long a qubit stays in the "1" state before it flips on its own due to noise. Longer T1 = better |
| T2 | How long a qubit keeps its quantum properties before they degrade. Longer T2 = better |
| backend.properties() | A function in Qiskit that returns the current error rates and T1/T2 values for each qubit on a device |
| Transpile | Converting your circuit into a version that runs on specific physical qubits of a real device |
| SQLite | A simple file-based database built into Python. We use it to store all experiment results |
| DDS (Device Drift Score) | A score we define in this project — a single number summarising how noisy the device is right now |

---

## 3. The Problem This Project Solves

IBM Quantum devices are shared machines — many users submit jobs to the same physical hardware at the same time. The noise on these devices is not fixed. It changes continuously based on how long ago the device was calibrated, the time of day, temperature, and other factors.

Right now:
- Users have no way to know if the device is in a good or bad state before submitting
- IBM recalibrates devices every few hours, but does not clearly announce when this happens
- Jobs submitted at a bad time or placed on noisy qubits give unreliable results — and users often do not know why

The core question this project answers:

> *"Can we predict when an IBM Quantum device will be most stable, on which qubits, and does actually waiting for those windows and picking better qubits give measurably better results?"*

---

## 4. What This Project Will Do (Objectives)

1. Collect real noise data from two IBM quantum devices over 4 to 6 weeks by running the same test circuits automatically every 2 to 3 hours
2. Track noise at the individual qubit level — some qubits are always noisier than others, and this changes over time
3. Define and compute the **Device Drift Score (DDS)** — a single composite number that summarises device health at each point in time
4. Find patterns: does noise drop after calibration? Is there a time-of-day pattern? Does circuit depth make noise worse faster?
5. Train a machine learning model to predict when the next stable window will be
6. Build a smart executor that uses those predictions to submit jobs at the right time on the right qubits
7. Run a controlled experiment to prove (or disprove) that this actually improves results
8. Compare the two IBM devices — do they drift together or independently?

---

## 5. What Is New About This Project

| What already exists | What this project adds |
|---|---|
| It is known that quantum devices have noise that changes over time | No one has built a complete closed-loop system — measure noise → score it → predict it → route jobs → verify the improvement — all on free IBM hardware |
| IBM calibration is known to affect output quality | A formally defined composite Device Drift Score (DDS) that combines circuit-level measurements with hardware-level data into one health number |
| DDS-style metrics typically use manually chosen weights | DDS weights are learned from real experimental data using regression — not guessed. The hypothesis weights are compared to the learned weights and the difference is reported as a finding. |
| IBM exposes per-qubit error rates | Using the *history* of per-qubit data over time — not just the current snapshot — to make smarter routing decisions |
| ML schedulers predict a single value and act on it | Uncertainty-aware scheduling: the Smart Executor checks both the predicted DDS and the model's confidence in that prediction before submitting. Low confidence = wait, even if the prediction looks good. |
| Individual noise studies exist for single devices | A side-by-side comparison of two IBM devices to see whether they drift together or independently |
| Scheduling ideas have been discussed in research papers | A complete, working system verified with real hardware results showing actual measured improvement |

**Potential IP note:** If the results support it, the DDS + smart scheduling pipeline could form the basis of a novel system claim. This will be noted in the final report.

---

## 6. Tools and Technologies

### 6.1 Quantum Tools

| Tool | What it does | How it is used here | How to get it |
|---|---|---|---|
| **IBM Quantum** (quantum.ibm.com) | Free access to real quantum hardware | Run test circuits on 2 real devices throughout the project | Create a free account at quantum.ibm.com |
| **Qiskit** | IBM's Python library for quantum computing | Build circuits, submit jobs, read results | `pip install qiskit` |
| **Qiskit IBM Runtime** | Connects Qiskit to IBM's cloud devices | Log in to IBM, submit jobs, get results back | `pip install qiskit-ibm-runtime` |
| **Qiskit Aer** | A simulator that runs quantum circuits locally on your laptop | Used in Week 1 to pre-compute ideal outputs for Circuit 3, and to test circuits before running on real hardware | `pip install qiskit-aer` |
| **backend.properties()** | An IBM API call that returns live per-qubit stats | Fetch error rates, T1, T2 after each run. Note: this API may be deprecated — always use the `get_device_stats()` wrapper defined in Section 17.1 | Built into Qiskit IBM Runtime |
| **transpile()** | Converts a circuit to run on specific physical qubits | Used to map circuits onto the most stable qubits chosen by our system | Built into Qiskit |

### 6.2 Data and ML Tools

| Tool | What it does | How it is used here | How to get it |
|---|---|---|---|
| **NumPy** | Math and array operations | Compute TVD, normalise values | `pip install numpy` |
| **SciPy** | Scientific computing | Run statistical tests: Mann-Whitney U, Welch's t-test, Pearson correlation | `pip install scipy` |
| **scikit-learn** | Machine learning | Train Linear Regression and Random Forest models to predict DDS | `pip install scikit-learn` |
| **Pandas** | Data tables and filtering | Load, filter, and query the SQLite data for analysis | `pip install pandas` |
| **Matplotlib** | Charts and plots | Plot DDS over time, depth-vs-TVD curves, fidelity comparison charts | `pip install matplotlib` |
| **Seaborn** | Statistical visualisation | Generate heatmaps (e.g. DDS by hour of day, qubit stability over time) | `pip install seaborn` |

### 6.3 Development Tools

| Tool | What it does | How it is used here | How to get it |
|---|---|---|---|
| **Python 3.10+** | Main programming language | All code is written in Python | python.org |
| **Jupyter Notebook** | Interactive coding environment | Run experiments, produce visualisations, write analysis | `pip install jupyter` |
| **SQLite** | Lightweight file-based database | Store every experiment run with its timestamp, TVD, DDS, and qubit data | Built into Python — use `import sqlite3` |
| **Python `schedule` library** | Runs a function automatically on a timer | Automatically submits circuits every 2-3 hours without needing to be present | `pip install schedule` |
| **GitHub** | Version control | Store all code, notebooks, and data — also used for sharing and review | github.com |

---

## 7. How the System Works (Architecture Overview)

The project runs in 4 phases, one after the other. Each phase takes the output of the previous phase as its input.

```
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 1 — DATA COLLECTION (Weeks 1-4)                          │
│                                                                 │
│  INPUT:  3 test circuits (Bell, GHZ, Parameterized Clifford)    │
│          Submitted automatically every 2-3 hours                │
│                                                                 │
│  RUNS ON: IBM Device A (primary) + IBM Device B (comparison)    │
│                                                                 │
│  OUTPUT: SQLite database with one row per circuit run:          │
│    - Timestamp, device ID, circuit type                         │
│    - Raw output counts (e.g. {"00": 450, "11": 550})            │
│    - TVD vs the known ideal output                              │
│    - Per-qubit: error rate, T1, T2, readout error               │
│    - Inferred calibration timestamp for that run                │
└──────────────────────────┬──────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 2 — DRIFT ANALYSIS (Week 5)                              │
│                                                                 │
│  INPUT:  SQLite database from Phase 1                           │
│                                                                 │
│  WHAT HAPPENS:                                                  │
│    - Compute DDS (Device Drift Score) at each timestamp         │
│    - Build per-qubit stability history for every qubit          │
│    - Find patterns: post-calibration dips, time-of-day cycles   │
│    - Build depth-vs-TVD curve (depths 5, 8, 10, 15)            │
│    - Compute cross-device drift correlation (Device A vs B)     │
│    - Run statistical significance tests on all findings         │
│                                                                 │
│  OUTPUT: Dataset with DDS column added + all pattern findings   │
│          Plots: DDS over time, heatmaps, depth-TVD curve        │
└──────────────────────────┬──────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 3 — PREDICTION MODEL (Week 6)                            │
│                                                                 │
│  INPUT:  Dataset with DDS values from Phase 2                   │
│                                                                 │
│  FEATURES FED TO MODEL:                                         │
│    - Hour of day (0-23)                                         │
│    - Mins since calibration (inferred via 17.2, not from IBM)   │
│    - Rolling average DDS of last 3 runs                         │
│    - DDS std deviation of last 5 runs                           │
│    - Qubit T1 trend (rising or falling over last 3 readings)    │
│    - Interaction: hour × mins_since_calibration                 │
│                                                                 │
│  TARGET: Predict the DDS value of the next run                  │
│                                                                 │
│  MODELS TRAINED:                                                │
│    - Linear Regression (simple baseline)                        │
│    - Random Forest (main model)                                 │
│                                                                 │
│  OUTPUT: Saved model file (.pkl)                                │
│          MAE report, feature importance chart                   │
│          The model can now say: "next window DDS = 0.23"        │
└──────────────────────────┬──────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 4 — SMART EXECUTION & VERIFICATION (Week 7)              │
│                                                                 │
│  INPUT:  Trained model from Phase 3                             │
│          Live qubit stability map (via get_device_stats(), 17.1)│
│                                                                 │
│  WHAT THE SMART EXECUTOR DOES:                                  │
│    1. Every 30 minutes: predicts DDS for the current window     │
│    2. If predicted DDS is too high: waits 30 minutes, checks again│
│    3. If predicted DDS is low enough: moves to step 4           │
│    4. Fetches fresh qubit rankings via get_device_stats()       │
│    5. Picks the top N most stable qubits                        │
│    6. Transpiles and submits the circuit on those qubits        │
│    7. Logs: predicted DDS, actual DDS, qubits used, final TVD   │
│                                                                 │
│  COMPARISON GROUPS:                                             │
│    - Group A: Smart execution (timing + stable qubit routing)   │
│    - Group B: Random timing, default qubit mapping              │
│    - Group C: High-DDS windows, default mapping (see 17.7)      │
│                                                                 │
│  OUTPUT: Fidelity comparison (2 or 3 groups — see 17.7)        │
│          "X% TVD reduction from smart execution"                │
└─────────────────────────────────────────────────────────────────┘
```

---

## 8. Feature Breakdown (What Each Part Does)

---

### F1 — Automated Data Collector

**What it does:** Runs automatically during Weeks 1-4, submitting test circuits to both IBM devices every 2-3 hours and saving everything to a database.

**Input:**
- 3 pre-built test circuits (Bell, GHZ, Parameterized Clifford)
- IBM API token (from your quantum.ibm.com account)
- Two target devices (e.g. ibm_brisbane and ibm_kyiv)
- A timer set to run every 2-3 hours using the Python `schedule` library

**What happens each cycle:**
- Connects to IBM using Qiskit IBM Runtime
- Submits each circuit with 1024 shots. (A "shot" is one run of the circuit. 1024 shots gives a probability distribution of outputs — you need many shots because quantum results are probabilistic.)
- **Job timeout rule:** Each submitted job has a maximum wait time of 4 hours. If the job has not completed within 4 hours, cancel it, log `status = 'timeout'` in SQLite, and skip that timestamp. Do not submit the next job until the current one resolves or times out.
- After a job finishes, fetches device stats using the `get_device_stats()` wrapper (see Section 17.1 — never call `backend.properties()` directly)
- Computes TVD by comparing the actual output to the saved ideal output for that circuit
- **Bad run check:** If TVD for a Bell or GHZ circuit is above 0.45, that run is almost certainly a hardware fault — not real noise. Flag it as `quality_flag = 'suspect'` and exclude it from DDS computation. Keep the row in the database — do not delete it. See Section 17.5 for the exact rule.
- **Calibration detection:** After each run, check whether the device's error rate dropped more than 15% since the last run. If yes, IBM likely just calibrated. Log this as `calibration_event = TRUE`. See Section 17.2 for the exact algorithm.
- Saves one row to SQLite

**Database output — one row per circuit run:**

| Column | Example | What it means |
|---|---|---|
| run_id | 1042 | Unique ID for this run |
| timestamp | 2026-07-15 14:32:00 | When the job ran |
| device_id | ibm_brisbane | Which IBM device |
| circuit_type | GHZ | Which test circuit |
| circuit_depth | 5 | How many gate layers |
| shots | 1024 | How many times the circuit ran |
| raw_counts | {"000":510,"111":514} | The actual output counts from IBM |
| tvd | 0.187 | How wrong the output was vs ideal |
| calibration_time | 2026-07-15 13:00:00 | When IBM last calibrated this device (inferred) |
| mins_since_calib | 92 | Minutes since the last calibration event |
| mean_qubit_error | 0.0043 | Average gate error rate across all qubits |
| qubit_t1_avg | 142.3 | Average T1 time across all qubits (microseconds) |
| qubit_t2_avg | 89.7 | Average T2 time across all qubits (microseconds) |
| quality_flag | ok | 'ok' = valid run, 'suspect' = excluded from DDS |
| calibration_event | FALSE | TRUE if a calibration was detected at this run |
| status | completed | 'completed', 'timeout', or 'failed' |
| burn_in | FALSE | TRUE for the first 20 valid runs — these used fixed DDS bounds, not observed min/max (see Section 17.4) |

**Tools used:** Qiskit, Qiskit IBM Runtime, `get_device_stats()` wrapper (Section 17.1), SQLite, Python schedule library

---

### F2 — Per-Qubit Stability Mapper

**What it does:** After each data collection run, builds a stability score for every individual qubit on the device. This tells us which qubits are currently reliable and which are noisy — so we can make smarter routing decisions later.

**Input:**
- Per-qubit data from `get_device_stats()` for each run (error rates, T1, T2, readout error)
- Previous qubit readings from SQLite (to track trends over time)

**What happens:**
- For each qubit, extracts: gate error rate, readout error, T1, T2
- Computes a Qubit Stability Score (QSS) per qubit. Formula: a weighted combination of normalised error rate, T1, and T2. Lower error + higher T1/T2 = higher QSS (more stable)
- Tracks QSS over time to build a history for each qubit
- At each timestamp, ranks all qubits from most stable to least stable

**Output:**
- A ranked qubit list at each timestamp (e.g., [qubit_4, qubit_7, qubit_1, ...] — best to worst)
- A qubit stability heatmap: rows = qubit IDs, columns = timestamps, colour = error rate (shows which qubits are consistently reliable vs consistently noisy)
- Stored in a separate SQLite table, used by the Smart Executor in Phase 4

**Tools used:** `get_device_stats()` wrapper (Section 17.1), NumPy, Pandas, Seaborn

---

### F3 — Device Drift Score (DDS) Engine

**What it does:** Takes several noise signals from each run and combines them into one number — the DDS — that summarises how healthy the device is at that moment.

**Input (all come from F1 and F2 output):**
- TVD of the Bell circuit at time t
- TVD of the GHZ circuit at time t
- TVD of the Clifford circuit at depth 10, at time t
- Mean gate error rate from the device at time t

**Formula:**
```
DDS(t) = 0.3 × norm(TVD_Bell(t))
        + 0.3 × norm(TVD_GHZ(t))
        + 0.2 × norm(TVD_Clifford_depth10(t))
        + 0.2 × norm(mean_gate_error_rate(t))

Where norm(x) = (x - min_observed) / (max_observed - min_observed)

⚠ IMPORTANT: Do NOT implement norm(x) using live observed min/max from the first run.
  The formula is undefined until enough data is collected.
  Use fixed reference bounds for the first 20 non-suspect runs (burn-in period).
  See cold-start rule below before writing any DDS computation code.
  Full burn-in procedure also in Section 17.4.
```

- DDS = 0.0 means the device is performing perfectly
- DDS = 1.0 means the device is very noisy and results are unreliable
- The weights (0.3, 0.3, 0.2, 0.2) are the **starting hypothesis only** — they are replaced by data-derived weights after Week 4 data collection. See "Weight Learning" below.

**Cold-start rule:** The normalisation formula needs a min and max to work. In the first few runs, you have no observed min/max yet. So for the first 20 valid (non-suspect) runs, use these fixed reference bounds instead:
- TVD: min = 0.0, max = 0.5
- mean_gate_error_rate: min = 0.0, max = 0.01

After 20 valid runs, switch to rolling observed min/max. Mark early rows in SQLite with `burn_in = TRUE` so you can distinguish them later.

**Why Bell and GHZ start with higher weight (0.3 each):** Their ideal outputs are perfectly known (50/50 split). Any deviation is pure noise. This makes them the cleanest starting signal. These are hypothesis weights only — the learned weights from the regression below replace them for all final DDS computations.

**Weight Learning — how the final weights are derived from data (run in Week 5):**

Instead of keeping the manually chosen weights, we let the data decide what each component is actually worth. After Weeks 1-4 data is collected, run a constrained linear regression where the four normalised DDS components are the inputs and the actual TVD of a real circuit run at that timestamp is the target. The regression finds the weights that best explain real observed output quality — not what we guessed upfront.

```python
from sklearn.linear_model import LinearRegression
import numpy as np

# X = the four normalised components at each valid (non-suspect) timestamp
X = df[['tvd_bell_norm', 'tvd_ghz_norm', 'tvd_clifford_norm', 'gate_error_norm']].values

# y = actual TVD of a real circuit run at that timestamp
# Use the Bell TVD as ground truth (cleanest signal)
y = df['tvd_bell'].values

# fit_intercept=False forces a pure weighted sum (no offset)
# positive=True forces all weights to be positive (physically required)
model = LinearRegression(fit_intercept=False, positive=True)
model.fit(X, y)

# Normalise so the four weights sum to 1.0
learned_weights = model.coef_ / model.coef_.sum()
print("Learned DDS weights:", learned_weights)
# Example output: [0.31, 0.28, 0.24, 0.17]
```

After computing learned weights:
1. Recompute DDS for all timestamps using the learned weights (replace any earlier DDS values in SQLite)
2. Add a column `dds_learned` alongside `dds_hypothesis` in SQLite so both can be compared
3. Report the difference: e.g. "hypothesis weight for gate error was 0.20, learned weight was 0.11 — the data shows gate error rate is less predictive of actual output quality than expected"
4. Use `dds_learned` (not `dds_hypothesis`) for all Phase 3 ML training and Phase 4 Smart Executor decisions

This makes the DDS formula mathematically justified from real data, not chosen by hand.

**Output:**
- A `dds_hypothesis` column and a `dds_learned` column added to each row in SQLite
- A plot comparing the two DDS timeseries — shows how much the learned weights changed the score
- A bar chart of hypothesis weights vs learned weights — one of the key research findings
- All downstream analysis uses `dds_learned`

**Tools used:** NumPy, Pandas, scikit-learn (LinearRegression), Matplotlib

---

### F4 — Drift Pattern Analyser

**What it does:** Looks for real, statistically confirmed patterns in the DDS data collected in Phase 1. This is where the research findings come from.

**Input:**
- Full SQLite dataset with DDS values, timestamps, calibration events, and circuit depths
- Data from both devices

**Four analyses to run:**

1. **Post-calibration recovery:** Does DDS drop after IBM calibrates the device? By how much, and for how long? This tells us whether there is a "golden window" right after calibration where jobs should be submitted.

2. **Time-of-day pattern:** Are certain hours of the day consistently better or worse? Compute the average DDS for each hour (0-23) and test whether the difference is statistically significant.

3. **Depth-vs-TVD curve:** Run the Clifford circuit at depths 5, 8, 10, and 15 gates. Plot TVD at each depth. This shows how quickly noise compounds as circuits get more complex.

4. **Cross-device correlation:** Compare the DDS of Device A and Device B over the same time period. Compute the Pearson correlation coefficient. This answers: do the two devices drift together (shared behaviour) or independently (each has its own pattern)?

**Output:**
- All findings reported with p-values — not just visual patterns but statistically tested
- DDS heatmap: X-axis = hour of day, Y-axis = week number, colour = DDS (shows time-of-day pattern visually)
- Depth-vs-TVD curve with error bars
- Cross-device correlation scatter plot + Pearson r value
- A written summary: "Post-calibration DDS drops by X on average and stays low for Y minutes"

**Tools used:** Pandas, SciPy (for Mann-Whitney U test, Pearson correlation), Matplotlib, Seaborn

---

### F5 — DDS Stability Predictor

**What it does:** Trains a machine learning model to predict what the DDS will be in the next time window. The Smart Executor uses this to decide whether to submit a job now or wait.

**Input — features fed to the model:**

| Feature name | What it is | Where it comes from |
|---|---|---|
| hour_of_day | Hour right now (0-23) | Current timestamp |
| mins_since_calibration | Minutes since the last detected calibration | Inferred from `calibration_event` column in SQLite (see Section 17.2) |
| rolling_dds_3 | Average DDS of the last 3 runs on this device | Computed from SQLite |
| dds_std_last_5 | Standard deviation of DDS over the last 5 runs — a device with stable low DDS looks very different from one that is fluctuating around a low average | Computed from SQLite |
| qubit_t1_trend | Is average T1 going up (+1), stable (0), or going down (-1) over the last 3 readings? | Computed from qubit history in SQLite |
| day_of_week | Day of the week (0=Monday, 6=Sunday) | Current timestamp |
| hour_x_mins_since_calib | hour_of_day × mins_since_calibration — this interaction captures that "2am right after calibration" is very different from "2am six hours after calibration" | Computed from the two features above |

**Target:** The DDS value of the next run. This is a regression problem — the model predicts a continuous number, not a category.

**Two models to train:**
- Linear Regression — simple and easy to interpret. Used as a baseline to compare against.
- Random Forest — the main model. Handles non-linear patterns and interactions between features.

**Train/test split:**
- Train on: Weeks 1-3 data
- Test on: Weeks 4-6 data (the model never sees this data during training)

**Confidence Score — uncertainty-aware prediction (this is an original contribution):**

A standard prediction model outputs one number: "next window DDS = 0.23." The problem is that this single number hides how confident the model actually is. A Random Forest is made of many individual decision trees (typically 100). Instead of just taking their average, we also look at how much they disagree with each other. High disagreement = the model is uncertain. Low disagreement = the model is confident.

After training, extract predictions from all individual trees for each input:

```python
import numpy as np

# Get predictions from every individual tree in the forest
tree_predictions = np.array([tree.predict(X) for tree in model.estimators_])
# Shape: (n_trees, n_samples) — e.g. (100, 150)

# Mean across trees = the point prediction (same as model.predict())
mean_pred = tree_predictions.mean(axis=0)

# Standard deviation across trees = the confidence score
# Low std = trees agree = model is confident
# High std = trees disagree = model is uncertain
std_pred = tree_predictions.std(axis=0)
```

Both `mean_pred` and `std_pred` are saved for every prediction made during Week 7. The Smart Executor uses both (see F6).

**Output:**
- Trained model saved as a `.pkl` file (standard scikit-learn format)
- MAE (Mean Absolute Error) on the test set — target is MAE < 0.1
- Feature importance chart — which input features contributed most to the predictions?
- Scatter plot of predicted DDS vs actual DDS on the test set
- Confidence distribution plot — histogram of `std_pred` values across the test set, showing how often the model is confident vs uncertain
- Add two columns to the execution log: `predicted_dds` (mean) and `prediction_confidence` (std)

**Tools used:** scikit-learn (LinearRegression, RandomForestRegressor), NumPy, Pandas, Matplotlib, joblib (for saving the model)

---

### F6 — DDS-Driven Smart Executor

**What it does:** Uses the trained prediction model and the qubit stability rankings to automatically submit jobs at the best time on the best qubits. Logs every detail so the results can be compared against the control groups.

**Input:**
- Trained DDS predictor model (.pkl file from F5)
- Current qubit rankings from F2 (updated via `get_device_stats()` before each submission)
- The circuit to run (any benchmark circuit)
- Two thresholds (both must be met before submitting):
  - DDS threshold: predicted DDS must be < 0.3
  - Confidence threshold: prediction standard deviation must be < 0.05
  - Both thresholds are tunable

**Step-by-step process (uncertainty-aware):**
1. Every 30 minutes, call the predictor with current features
2. Extract both the mean prediction (`predicted_dds`) and the spread across trees (`prediction_confidence` = std)
3. **Gate 1 — DDS check:** If `predicted_dds` ≥ 0.3: wait 30 minutes, check again. The window looks noisy.
4. **Gate 2 — Confidence check:** If `predicted_dds` < 0.3 BUT `prediction_confidence` ≥ 0.05: wait 30 minutes, check again. The window looks good but the model is uncertain — do not trust it.
5. Only if BOTH gates pass (`predicted_dds` < 0.3 AND `prediction_confidence` < 0.05): continue to step 6
6. Fetch fresh qubit rankings via `get_device_stats()` (Section 17.1)
7. Select the top N qubits (N = the number of qubits the circuit needs)
8. Call `transpile(circuit, backend, initial_layout=[selected qubits])` to map the circuit onto those specific qubits
9. Submit the job to IBM
10. When the job finishes: compute the actual TVD, compute the actual DDS, and record both
11. Save everything to SQLite

**Why two gates matter:** A prediction of DDS = 0.22 when all recent runs were stable is very trustworthy. The same prediction of DDS = 0.22 when recent runs have been fluctuating wildly is much less trustworthy. The confidence gate catches the second case and prevents wasted submissions during uncertain periods.

**Database output — one row per smart execution:**

| Column | Example | What it means |
|---|---|---|
| execution_id | 201 | Unique ID |
| timestamp | 2026-08-10 09:15:00 | When the job was submitted |
| group | smart | Which group: smart / random / high-dds |
| predicted_dds | 0.21 | Mean DDS predicted across all trees |
| prediction_confidence | 0.031 | Std of tree predictions — lower = more confident |
| actual_dds | 0.19 | What DDS actually was when the job ran |
| qubits_used | [4, 7, 1] | Which qubits were selected |
| tvd | 0.091 | Final output error |
| fidelity_improvement | 18.3% | TVD improvement vs the average of Group B |

**Extra analysis in Week 7:** After collecting all results, also plot `prediction_confidence` vs `actual_dds_error` (how wrong the prediction was). If the confidence score is working, high-confidence predictions should be more accurate than low-confidence ones. This is reported as a separate finding.

**Tools used:** scikit-learn (for model inference), NumPy, Qiskit transpile(), Qiskit IBM Runtime, SQLite, Python schedule

---

### F7 — Results Dashboard (Jupyter Notebook)

**What it does:** Pulls together all collected data and produces every chart and table needed for the final report.

**Input:**
- Full SQLite database (all phases)
- Trained model output files
- Smart execution results (2 or 3 groups depending on Week 7 outcome — see Section 17.7; Group C is included only if 15 or more high-DDS windows were captured naturally)

**Output — all charts and tables:**

| Output | What it shows |
|---|---|
| Fidelity comparison table | Mean TVD ± standard deviation for Group A (smart) vs Group B (random). Group C added if available. Primary result is always A vs B. |
| DDS timeseries plot | DDS over 6 weeks for both devices — shows drift patterns visually |
| Hypothesis vs learned weights bar chart | Side-by-side comparison of the starting weights (0.3, 0.3, 0.2, 0.2) vs the data-derived learned weights — shows what the data actually revealed about each component's importance |
| DDS hypothesis vs learned comparison plot | Timeseries of dds_hypothesis and dds_learned overlaid — shows how much the learned weights changed the score in practice |
| DDS heatmap | Hour of day on X-axis, week on Y-axis, colour = DDS — shows time-of-day pattern |
| Qubit stability heatmap | Qubit ID on one axis, timestamp on the other, colour = error rate — shows which qubits are reliably good |
| Depth-vs-TVD curve | TVD measured at circuit depths 5, 8, 10, 15 — shows how noise grows as circuits get deeper |
| Cross-device correlation plot | Scatter plot of Device A DDS vs Device B DDS — shows whether they drift together |
| Prediction accuracy plot | Scatter of predicted DDS vs actual DDS — shows how good the model is |
| Confidence vs prediction error plot | Scatter of prediction_confidence vs how wrong the prediction actually was — confirms whether high confidence = more accurate |
| Feature importance chart | Which input features mattered most for the prediction model |

All plots are saved as 300 DPI PNG files, ready to include in the final report.

**Tools used:** Pandas, Matplotlib, Seaborn, Jupyter Notebook

---

## 9. The Three Test Circuits

These circuits are fixed — they never change throughout the project. Running the exact same circuit over and over is what lets us measure how the *device* changes, not the circuit.

### Circuit 1 — Bell State (Shallow)
- **Gates:** One H gate on qubit 0, then one CNOT gate between qubit 0 and qubit 1
- **Depth:** About 2 gate layers
- **Ideal output:** Exactly 50% "00" and 50% "11"
- **Why we use it:** It is the simplest entangled circuit. If the ideal output is perfectly 50/50, any deviation from that is caused directly by noise. This makes it the cleanest noise signal we have.

### Circuit 2 — GHZ State (Medium depth)
- **Gates:** H gate on qubit 0, then CNOT gates chained across 3 qubits (qubit 0 → 1, qubit 0 → 2)
- **Depth:** About 5 gate layers
- **Ideal output:** Exactly 50% "000" and 50% "111"
- **Why we use it:** More gates than Bell, so it is more sensitive to mid-level noise. It still has a perfectly known ideal output, making TVD straightforward to compute.

### Circuit 3 — Parameterized Clifford (Variable depth)
- **Gates:** A structured mix of H, CNOT, and S gates
- **Depth:** Run at four different depths in each session: 5, 8, 10, and 15 gate layers
- **Ideal output:** Cannot be written down by hand. Instead, generate it once in Week 1 using Qiskit Aer (the local simulator), save each depth's output as a JSON file, and load that file every time TVD needs to be computed. See Section 17.3 for exact code.
- **Why we use it:** Running the same circuit at different depths lets us build the depth-vs-TVD curve — showing how quickly noise compounds as circuits get more complex.

---

## 10. Device Drift Score — Full Definition

```
DDS(t) = 0.3 × norm(TVD_Bell(t))
        + 0.3 × norm(TVD_GHZ(t))
        + 0.2 × norm(TVD_Clifford_depth10(t))
        + 0.2 × norm(mean_gate_error_rate(t))

Where norm(x) = (x - min_observed) / (max_observed - min_observed)

⚠ IMPORTANT: Do NOT implement norm(x) using live observed min/max from the first run.
  The formula is undefined until enough data is collected.
  Use fixed reference bounds for the first 20 non-suspect runs (burn-in period).
  See cold-start rule in F3 above before writing any DDS computation code.
  Full burn-in procedure is also in Section 17.4.
```

**Scale:** DDS = 0.0 means perfectly stable. DDS = 1.0 means very noisy and unreliable.

**What each DDS range means and what to do:**

| DDS value | Device state | What the Smart Executor does |
|---|---|---|
| 0.0 – 0.25 | Very good — low noise | Submit the job immediately |
| 0.25 – 0.50 | Acceptable — some noise | Submit but log it as a moderate-quality run |
| 0.50 – 0.75 | Noisy — avoid if possible | Wait for a better window |
| 0.75 – 1.0 | Very noisy — do not submit | Skip this window entirely |

**These weights are a starting hypothesis only — they will be replaced by learned weights.**

The hypothesis reasoning:
- Bell and GHZ start at 0.3 each because their ideal outputs are perfectly known — cleanest noise signal
- Clifford starts at 0.2 because it is deeper and more sensitive, but its ideal output is harder to compute
- Hardware error rate starts at 0.2 as a direct hardware measurement independent of circuit behaviour

In Week 5, after all data is collected, a constrained linear regression is run to learn what the weights should actually be from the data (see F3 — Weight Learning). The learned weights replace the hypothesis weights for all DDS computations used in Phase 3 and Phase 4. The comparison between hypothesis weights and learned weights is reported as a research finding — it shows which components are actually most predictive of real output quality.

---

## 11. What We Are Measuring

| Metric | What it measures | Goal |
|---|---|---|
| TVD (Total Variation Distance) | How wrong each circuit output is compared to ideal. 0 = perfect. | Measured and reported — no fixed target |
| DDS (Device Drift Score) | Overall device health at a given time. 0 = best, 1 = worst. | Defined by us — lower is better |
| Learned DDS weights | The data-derived weights that replace the hypothesis weights after regression | Reported and compared to hypothesis — difference is a finding |
| Fidelity improvement % | How much TVD is reduced in the smart group vs the random group | Aim for > 10% |
| Prediction MAE | How close the ML model's DDS predictions are to actual DDS values | Target: MAE < 0.1 |
| Prediction confidence (std) | How much the Random Forest trees disagree — lower = more confident | Measured — used as Gate 2 in the Smart Executor |
| Confidence calibration | Does high confidence actually correlate with lower prediction error? | Confirmed if Pearson r between confidence and error is > 0.3 |
| Qubit routing benefit | TVD reduction from picking stable qubits alone, measured separately from timing | Measured and reported separately in Week 7 |
| Cross-device Pearson r | Whether Device A and Device B drift together (r close to 1) or independently (r close to 0) | Measured — any result is a valid finding |
| Post-calibration recovery time | How many minutes after calibration the DDS stays low | Measured — this becomes the basis of the scheduling rule |

---

## 12. Week-by-Week Plan

### Weeks 1-2 — Setup and Pilot

- Create a free IBM Quantum account at quantum.ibm.com
- Select 2 devices: use `least_busy()` in Qiskit to find two consistently available free-tier backends
- Install all required libraries:
  `pip install qiskit qiskit-ibm-runtime qiskit-aer numpy scipy scikit-learn pandas matplotlib seaborn schedule jupyter`
- Build all 3 benchmark circuits in Qiskit
- Generate and save ideal output distributions for all 4 Clifford circuit depth variants using Aer (see Section 17.3)
- Write the SQLite schema with all columns listed in F1
- Write the data collection script — including the `get_device_stats()` wrapper (Section 17.1), calibration detection (Section 17.2), bad run detection (Section 17.5), and job timeout logic (Section 17.6)
- Run 20-30 manual pilot jobs on both devices to confirm the database is logging correctly
- Set up the Python `schedule` library to run the collection script automatically every 2-3 hours — verify it runs without manual input

### Weeks 3-4 — Main Data Collection

- Automated collection running continuously on both devices
- Every 2-3 hours: submit all 3 circuits (6 circuit variants in total — Bell, GHZ, Clifford at depths 5, 8, 10, 15) to both devices
- After each job: fetch device stats via `get_device_stats()` wrapper (Section 17.1) — never call `backend.properties()` directly
- Apply calibration event detection after every run (Section 17.2)
- Apply bad run detection before writing each row (Section 17.5)
- Apply job timeout logic throughout (Section 17.6)
- Target: 150-200 collection timestamps, approximately 800-1000 total circuit runs
- Do not analyse during this period — just make sure data is flowing in cleanly and the scheduler is not dropping runs

### Week 5 — Analysis, Weight Learning, and Pattern Discovery

- Compute TVD for all runs (using saved ideal JSON files for Clifford circuits)
- Compute DDS for all valid (non-suspect) timestamps using hypothesis weights (0.3, 0.3, 0.2, 0.2) and burn-in rule (Section 17.4) — store as `dds_hypothesis`
- **Learn DDS weights from data:** Run the constrained linear regression described in F3 on all Weeks 1-4 non-suspect data. Store learned weights. Recompute DDS using learned weights and store as `dds_learned`. All downstream work uses `dds_learned`.
- Produce the hypothesis vs learned weights bar chart and the overlaid timeseries comparison plot
- Build per-qubit stability history for all qubits
- Run all four analyses described in F4: post-calibration recovery, time-of-day pattern, depth-vs-TVD curve, cross-device correlation — all using `dds_learned`
- Run statistical significance tests on every finding — report p-values, not just visual patterns
- Write up what was actually found — these are the research results

### Week 6 — Prediction Model with Confidence Scoring

- Compute all ML features from SQLite data using `dds_learned` as the target (see feature table in F5)
- Train Linear Regression and Random Forest on Weeks 1-3 data
- Evaluate both models on Weeks 4-6 data (held-out, never seen during training)
- Report MAE for both models, produce the prediction vs actual scatter plot
- Extract per-tree predictions from the Random Forest to compute `prediction_confidence` (std across trees) for every prediction in the test set — see F5
- Produce the confidence distribution plot and the confidence vs prediction error scatter plot
- Produce the feature importance chart for the Random Forest
- Save the best model as a `.pkl` file

### Week 7 — Smart Execution and Verification

- Deploy the Smart Executor (F6) using the saved model
- Collect 25 Group A (smart) runs and 25 Group B (random) runs as the primary comparison
- **Group C:** After any completed run where the rolling DDS of the last 2 runs is ≥ 0.5, immediately submit a Group C job with default qubit mapping. If fewer than 15 Group C jobs occur naturally by the end of Week 7, drop Group C and report a two-group result. Do not force or manufacture noisy conditions.
- Run a one-tailed Mann-Whitney U test comparing Group A and Group B TVD distributions. Report the p-value. If p < 0.05, the improvement is statistically significant.
- Also run a separate comparison: same-timing jobs with stable qubit routing vs same-timing jobs with default routing. This isolates the benefit of qubit routing from the benefit of timing.
- Produce the final fidelity comparison table — this is the headline result of the whole project

### Week 8 — Write-up and Wrap-up

- Write the final report: problem statement, method, DDS definition, all analysis findings, fidelity results, and conclusion
- Include a "Potential IP Contribution" section noting the DDS + smart execution pipeline as a novel system
- Clean up the GitHub repository: add README, requirements.txt, all notebooks, and the dataset
- Prepare slides for the project presentation

---

## 13. What We Expect to Find

These are hypotheses — predictions made before the data is collected. The actual measured numbers are the contribution of this project.

1. **A post-calibration golden window exists.** DDS will drop to its lowest point in the 30-90 minutes right after IBM calibrates a device, then gradually rise until the next calibration. If confirmed, this gives a reliable, schedulable window for submitting sensitive jobs.

2. **Noise gets worse faster as circuits get deeper.** The depth-vs-TVD curve will not be a straight line. TVD will likely grow faster after around 8 gate layers. Measuring this precisely at depths 5, 8, 10, and 15 on real hardware is a new data contribution.

3. **Qubit routing helps independently of timing.** Even when two jobs are submitted at the same time, the one routed to the best-ranked stable qubits should give lower TVD. This separates the routing benefit from the timing benefit.

4. **The two devices drift independently.** Device A and Device B likely have different calibration schedules and different physical conditions. If confirmed, this means you can always pick the less-drifted device at any given moment — which is better than committing to one device.

5. **DDS is predictable.** Minutes since calibration and rolling DDS history should be the strongest predictors. The goal is for the Random Forest model to reach MAE < 0.1 on the held-out test weeks.

6. **The learned DDS weights will differ from the hypothesis weights.** The hypothesis assigns equal weight to Bell and GHZ (0.3 each) and lower weight to gate error rate (0.2). The regression may reveal that gate error rate is actually less correlated with real output quality than expected, while the Clifford circuit (being deeper) may prove more predictive than its starting weight suggests. Whatever the data shows, the comparison between hypothesis and learned weights is a research finding.

7. **High prediction confidence will correlate with lower prediction error.** If the confidence score is working correctly, predictions where the Random Forest trees strongly agree (low std) should be more accurate than predictions where trees disagree (high std). A Pearson correlation between `prediction_confidence` and `|predicted_dds - actual_dds|` above 0.3 confirms that the confidence score is a useful signal, not just a number.

**Important:** If any of these turn out to be wrong — for example, if noise is completely unpredictable — that is still a valid and useful finding. Document everything honestly, including null results.

---

## 14. Deliverables

| Deliverable | What it contains |
|---|---|
| GitHub repository | All Python scripts, Jupyter notebooks, README, requirements.txt |
| SQLite dataset | Complete experiment log — all ~1000 runs with timestamps, TVD, DDS, qubit data |
| Drift analysis notebook | Phase 2 analysis: all 4 pattern analyses with plots and p-values |
| DDS specification document | Full formula definition, weight rationale, burn-in rule, normalization method |
| Trained prediction model | Random Forest `.pkl` file + MAE report + feature importance chart |
| Smart executor script | Fully working timing + routing executor with logging |
| Verification results | Fidelity comparison table (Group A vs B, and Group C if available) with statistical test |
| Final report | Full methodology, findings, results, conclusion, and potential IP contribution note |

---

## 15. Risks and How to Handle Them

| Risk | Why it might happen | How to handle it |
|---|---|---|
| IBM queue times are too long | Free-tier devices are shared — queue waits can be 2-6 hours | Use `least_busy()` to pick the least-busy device at submission time; the 4-hour timeout rule in Section 17.6 handles stalled jobs automatically |
| A device goes offline | IBM takes devices down for maintenance periodically | Running on 2 devices means if one goes down, collection continues on the other |
| Drift turns out to be completely random | The noise might genuinely have no pattern | This is still a publishable finding. The DDS metric itself and the cross-device comparison remain valid contributions. |
| The ML model predicts poorly | Quantum noise might be hard to predict with these features | Report this honestly. The qubit routing benefit is a separate, independent contribution that does not depend on prediction accuracy. |
| Not enough data points collected | Queue delays reduce how many timestamps can be collected | Drop collection interval to every 4-6 hours and prioritise quality of data over quantity |
| Both devices turn out to drift together | They might share calibration schedules or be in the same physical environment | Still a finding — it means IBM devices behave as a coordinated fleet, which is useful to know |

---

## 16. Budget

| Item | Cost |
|---|---|
| IBM Quantum access — 2 devices | Free (quantum.ibm.com free tier) |
| All Python libraries | Free (pip install) |
| Compute — local machine only | $0 (the ML models are small and run on any laptop) |
| Storage — SQLite file on disk | $0 |
| **Total** | **$0** |

This project requires no funding, no institutional computing resources, and no special hardware. Everything runs on a laptop with a free IBM Quantum account.

---

## 17. AI Execution Notes

This section is only for the AI agent that will execute this project step by step. Every ambiguous decision has been resolved here so no guessing is needed.

---

### 17.1 — IBM API Fallback (Read This Before Writing Any Data Collection Code)

IBM Quantum has been moving away from the older `backend.properties()` API. Before writing the data collector in Week 1, test whether `backend.properties()` returns valid data on the selected devices. Then write a single wrapper function that the rest of the code always calls — never call the IBM API directly from other parts of the code.

**Primary method — use this if it works:**
```python
props = backend.properties()
t1 = props.qubit_property(i, 'T1')
t2 = props.qubit_property(i, 'T2')
gate_error = props.gate_error('cx', [i, j])
readout_error = props.readout_error(i)
```

**Fallback method — use this if `backend.properties()` is deprecated or returns None:**
```python
# Gate errors via backend.target
gate_error = backend.target['cx'][(i, j)].error

# Per-qubit T1/T2 via qubit_properties
qp = backend.qubit_properties(i)
t1 = qp.t1
t2 = qp.t2

# Readout error — extract from target, or set to None if unavailable
```

Write one function called `get_device_stats(backend, qubit_index)` that tries the primary method first and falls back automatically. Every other part of the code calls this function only.

---

### 17.2 — How to Detect IBM Calibration Events

IBM does not tell you when it calibrates a device. You infer it by watching the error rate drop suddenly between consecutive readings. Use this exact logic after every data collection run:

```
After every data collection run:
1. Fetch the current mean_gate_error for the device
2. Look up the previous run's mean_gate_error for the same device from SQLite
3. Compute: drop_pct = (prev_error - curr_error) / prev_error
4. If drop_pct > 0.15 (error dropped by more than 15%):
     → Set calibration_event = TRUE for this row
     → Set calibration_time = this row's timestamp
     → This becomes the new reference time for mins_since_calibration
       for all future rows, until the next calibration_event = TRUE
5. If drop_pct <= 0.15:
     → Set calibration_event = FALSE
     → Compute mins_since_calibration = (current_timestamp - last known calibration_time)
```

For the very first row ever collected: set `calibration_event = TRUE` and `mins_since_calibration = 0` since there is no previous run to compare against.

---

### 17.3 — Generating Ideal Outputs for the Clifford Circuit (Do This Once in Week 1)

The Clifford circuit's ideal output cannot be computed by hand. Run it through the Qiskit Aer simulator once at the start of the project and save the result as a JSON file for each depth. Load that file every time TVD needs to be computed — never regenerate it.

```python
from qiskit_aer import AerSimulator
from qiskit import transpile
import json

simulator = AerSimulator(method='statevector')
depths = [5, 8, 10, 15]

for depth in depths:
    circuit = build_clifford_circuit(depth)  # your circuit builder function
    circuit.save_statevector()
    compiled = transpile(circuit, simulator)
    result = simulator.run(compiled).result()
    statevector = result.get_statevector()

    # Convert statevector to a probability distribution
    probs = {format(i, f'0{circuit.num_qubits}b'): abs(amp)**2
             for i, amp in enumerate(statevector)}

    with open(f'ideal_clifford_depth{depth}.json', 'w') as f:
        json.dump(probs, f)
```

Load the saved JSON at the start of every data collection run. The circuit definition must stay exactly the same throughout the project — if the circuit changes, the stored ideal output becomes invalid.

---

### 17.4 — DDS Burn-In Rule (Cold Start)

The DDS normalisation formula divides by `(max_observed - min_observed)`, which is undefined on the first run (no prior data) and unreliable for the first few runs (too little data to know the true range).

**Rule — follow this exactly:**
- For the first 20 completed, non-suspect runs per device: use these fixed reference bounds for normalisation:
  - TVD: min = 0.0, max = 0.5
  - mean_gate_error_rate: min = 0.0, max = 0.01
- After run number 20 (counting only non-suspect runs): switch to rolling observed min/max computed from all non-suspect runs collected so far. Update this rolling range after every new valid run.
- In the SQLite database, set `burn_in = TRUE` for any row where fixed bounds were used, and `burn_in = FALSE` for rows that used rolling observed bounds.
- Include all rows (burn-in and non-burn-in) in all analyses. The `burn_in` column lets you filter or note them separately when writing up results.

---

### 17.5 — How to Flag Bad Runs

Run this check immediately after computing TVD for each run, before writing to SQLite:

```
If circuit_type == 'Bell'  AND tvd > 0.45:   set quality_flag = 'suspect'
If circuit_type == 'GHZ'   AND tvd > 0.45:   set quality_flag = 'suspect'
Otherwise:                                     set quality_flag = 'ok'
```

Why 0.45? The ideal Bell output is exactly 50/50. A TVD of 0.45 means almost all shots landed on one outcome — this is a hardware fault, not ordinary noise.

Suspect rows must:
- Still be written to SQLite (do not delete them)
- Be excluded from DDS computation
- Be excluded from ML model training and evaluation
- Not count toward the 20-run burn-in counter (only 'ok' runs count)
- Be excluded from the Week 7 fidelity comparison

In the final report, state the total number of suspect runs and the percentage of total runs they represent.

---

### 17.6 — Job Timeout and Queue Handling

IBM free-tier queue times can range from minutes to several hours. The scheduler must handle jobs that take too long or fail.

```
For each scheduled circuit submission:
1. Submit the job and record the submission_time in SQLite
2. Every 10 minutes: check job.status()
3. If job.status() == 'DONE' within 4 hours: process results normally
4. If 4 hours pass without completion:
     → Call job.cancel()
     → Write a row to SQLite with: status = 'timeout', tvd = NULL, dds = NULL
     → Do not start the next scheduled submission until this one is resolved
5. If job.status() == 'ERROR' at any point:
     → Write a row with: status = 'failed'
     → Move on to the next scheduled submission

Never submit more than 1 job per device at a time.
The scheduler must be blocking — wait for the current job to finish (or timeout)
before submitting the next one. Do not run jobs in parallel on the same device.
```

---

### 17.7 — How Group C Works in Week 7

Group C (high-DDS baseline) represents jobs submitted when the device is known to be in a noisy state. This cannot be manufactured artificially — it must happen naturally during the collection period.

**Rule:**
- After any completed run where the rolling DDS of the last 2 runs for that device is ≥ 0.5, immediately submit one Group C job using the default IBM qubit mapping (no `initial_layout` override in transpile)
- If fewer than 15 Group C jobs are collected naturally by the end of Week 7: drop Group C from the analysis entirely and report a two-group comparison (Group A vs Group B only)
- Report whether the experiment ended up as a 2-group or 3-group comparison, and why
- The primary comparison that determines whether the project succeeded is always Group A (smart) vs Group B (random)

---

### 17.8 — What Success Looks Like

| Level | What it means | What needs to be true |
|---|---|---|
| Minimum — project is complete | All core work was done and documented honestly | DDS timeseries collected, post-calibration pattern tested, depth-TVD curve produced, final report written |
| Target — project is a strong result | The prediction and scheduling both worked | ML model MAE < 0.1 on test data, Group A shows > 10% TVD improvement over Group B with p < 0.05 |
| Stretch — project is publication-ready | Everything worked including the cross-device component | Cross-device routing arbitration demonstrated, Group C captured naturally (3-group comparison completed), all null results documented |

If the Target level is not reached, document exactly what happened and why. A clear, honest account of what was attempted and what was found — even if the main result did not work — is still a complete project.

---

### 17.9 — Data-Derived Weight Learning and Confidence Score (Implementation Details)

**Part A — Weight Learning (run once at the start of Week 5)**

After Weeks 1-4 data collection is complete, run this before doing any other Week 5 analysis:

```python
from sklearn.linear_model import LinearRegression
import numpy as np
import pandas as pd
import json

# Load all non-suspect, completed Bell circuit rows from SQLite
# Bell TVD is used as ground truth because it has the cleanest known ideal output
df = pd.read_sql("""
    SELECT tvd_bell_norm, tvd_ghz_norm, tvd_clifford_norm, gate_error_norm, tvd
    FROM runs
    WHERE quality_flag = 'ok' AND burn_in = FALSE
    AND status = 'completed' AND circuit_type = 'Bell'
""", conn)

X = df[['tvd_bell_norm', 'tvd_ghz_norm',
        'tvd_clifford_norm', 'gate_error_norm']].values
y = df['tvd'].values  # actual Bell TVD = ground truth output quality

# fit_intercept=False = pure weighted sum (no offset term)
# positive=True = all weights must be positive (physically required)
model = LinearRegression(fit_intercept=False, positive=True)
model.fit(X, y)

# Normalise so the four weights sum to 1.0
learned_weights = model.coef_ / model.coef_.sum()
w_bell, w_ghz, w_clifford, w_gate = learned_weights

print(f"Hypothesis weights: Bell=0.30, GHZ=0.30, Clifford=0.20, GateError=0.20")
print(f"Learned weights:    Bell={w_bell:.3f}, GHZ={w_ghz:.3f}, "
      f"Clifford={w_clifford:.3f}, GateError={w_gate:.3f}")

# Save for use by all downstream code
with open('learned_dds_weights.json', 'w') as f:
    json.dump({'bell': w_bell, 'ghz': w_ghz,
               'clifford': w_clifford, 'gate_error': w_gate}, f)
```

After computing learned weights:
1. Recompute DDS for every non-suspect row using the learned weights — store as `dds_learned` in SQLite
2. Keep the original `dds_hypothesis` column — never overwrite it
3. All Phase 3 (ML training) and Phase 4 (Smart Executor) work uses `dds_learned` only
4. If the regression produces unexpected results (e.g. one weight collapses to near zero), report this honestly — do not silently discard and fall back to hypothesis weights without noting it

**Part B — Confidence Score (used during Week 6 training and Week 7 execution)**

After training the Random Forest in Week 6, use this function everywhere instead of `model.predict()`:

```python
import numpy as np

def predict_with_confidence(model, X):
    """
    Returns the mean DDS prediction and a confidence score.
    Confidence score = std of predictions across all trees.
    Lower std = trees agree = model is more confident.
    Higher std = trees disagree = model is uncertain.
    """
    tree_preds = np.array([tree.predict(X) for tree in model.estimators_])
    # shape: (n_trees, n_samples)
    mean_pred = tree_preds.mean(axis=0)
    std_pred  = tree_preds.std(axis=0)
    return mean_pred, std_pred
```

During Week 7, the Smart Executor calls this every 30 minutes:

```python
X_now = build_features(current_timestamp, sqlite_conn)
mean_dds, conf_std = predict_with_confidence(model, X_now.reshape(1, -1))

DDS_THRESHOLD  = 0.30   # predicted DDS must be below this to submit
CONF_THRESHOLD = 0.05   # prediction std must be below this to submit

if mean_dds[0] < DDS_THRESHOLD and conf_std[0] < CONF_THRESHOLD:
    submit_job(...)   # both gates passed
else:
    log_skipped_window(mean_dds[0], conf_std[0])  # one or both gates failed
    # wait 30 minutes and check again
```

Log every check (submit or skip) with both values so you can analyse gate behaviour later.

**Confidence calibration check (end of Week 7):**

```python
from scipy.stats import pearsonr

# For all Group A submitted jobs:
prediction_error = abs(df_smart['predicted_dds'] - df_smart['actual_dds'])
confidence       = df_smart['prediction_confidence']

r, p = pearsonr(confidence, prediction_error)
print(f"Confidence calibration: r={r:.3f}, p={p:.4f}")
# r > 0.3 and p < 0.05: confidence score is a valid signal — report as confirmed
# r near 0: confidence score did not correlate with accuracy — report this honestly
```

Report this r value in the final report regardless of the outcome. Both results are valid findings.

