"""Train the fault classifier and measure it on separate simulation runs.

    python scripts/train.py path/to/rdata_folder

Training uses runs 1 to 80 of the training files. Scores come from runs 1 to 10 of the
testing files, which are different, longer simulations. The shifts shown in the app are runs 11
to 22 of the testing files, so they are in neither set.
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from rootcause.features import MINUTES_PER_SAMPLE, call, windows
from rootcause.process import SHIFTS
from scripts.rdata import read_frame

ROOT = Path(__file__).resolve().parent.parent
ONSET_TRAIN, ONSET_TEST = 20, 160
# Faults 3, 9 and 15 leave the sensors looking normal in this data (a well known property of
# this benchmark), so the model is not taught to guess at them. They are still scored.
HIDDEN = (3, 9, 15)
TEST_ENDS = range(20, 961, 5)


def runs_of(frame: np.ndarray) -> dict[tuple[int, int], np.ndarray]:
    """Split kept rows into {(fault, run): samples x sensors}."""
    keys = frame[:, 0].astype(int) * 1000 + frame[:, 1].astype(int)
    return {(int(k) // 1000, int(k) % 1000): frame[keys == k, 3:] for k in np.unique(keys)}


def load(folder: Path, name: str, keep) -> dict:
    return runs_of(read_frame(folder / f"TEP_{name}.RData", keep))


def main(folder: Path):
    check = load(folder, "FaultFree_Training", lambda f, r: r <= 500)
    normal = {key: run for key, run in check.items() if key[1] <= 450}
    stacked = np.concatenate(list(normal.values()))
    mean, std = stacked.mean(axis=0), stacked.std(axis=0) + 1e-6

    faulty = load(folder, "Faulty_Training", lambda f, r: r <= 80)
    x, y = [], []
    for (_, _), run in normal.items():
        x.append(windows(run, range(20, 501, 20), mean, std))
        y += [0] * len(x[-1])
    for (fault, _), run in faulty.items():
        if fault in HIDDEN:
            continue
        # Start once at least half the window is from after the fault began.
        x.append(windows(run, range(ONSET_TRAIN + 10, 501, 12), mean, std))
        y += [fault] * len(x[-1])
    x, y = np.concatenate(x), np.array(y)
    print("training windows", x.shape, flush=True)
    model = RandomForestClassifier(
        n_estimators=80,
        max_depth=14,
        min_samples_leaf=8,
        class_weight="balanced_subsample",
        n_jobs=2,
        random_state=7,
    ).fit(x, y)

    tests = load(folder, "Faulty_Testing", lambda f, r: r <= 22)
    healthy = load(folder, "FaultFree_Testing", lambda f, r: r <= 22)
    # Only raise an alarm above the level that healthy runs held back from training rarely reach.
    held = [run for (_, number), run in check.items() if number > 450]
    scores = model.predict_proba(np.concatenate([windows(r, range(20, 501, 5), mean, std) for r in held]))
    threshold = float(np.quantile(scores[:, 1:].max(axis=1), 0.99))
    print("alarm threshold", threshold)

    def call_all(run):
        return call(model.predict_proba(windows(run, TEST_ENDS, mean, std)), model.classes_, threshold)

    ends = np.array(TEST_ENDS)
    calls = {key: call_all(run) for key, run in tests.items() if key[1] <= 10}
    quiet = np.concatenate([call_all(run) for key, run in healthy.items() if key[1] <= 10])
    faults = []
    for fault in range(1, 21):
        settled, delays = [], []
        for run in range(1, 11):
            named = calls[fault, run]
            settled += list(named[ends >= ONSET_TEST + 20] == fault)
            # First time after onset that three checks in a row name the right fault.
            right = (named == fault) & (ends > ONSET_TEST)
            streak = next((i for i in range(2, len(ends)) if right[i - 2 : i + 1].all()), None)
            delays.append(None if streak is None else int(ends[streak] - ONSET_TEST) * MINUTES_PER_SAMPLE)
        found = sorted(d for d in delays if d is not None)
        faults.append(
            {
                "fault": fault,
                "right": round(float(np.mean(settled)), 3),
                "found_runs": len(found),
                "median_minutes": found[len(found) // 2] if found else None,
            }
        )
        print(faults[-1], flush=True)
    metrics = {
        "faults": faults,
        "overall": round(float(np.mean([f["right"] for f in faults])), 3),
        "false_alarm": round(float(np.mean(quiet != 0)), 3),
        "test_runs_per_fault": 10,
        "threshold": round(threshold, 4),
    }
    print("overall", metrics["overall"], "false alarms", metrics["false_alarm"])

    (ROOT / "model").mkdir(exist_ok=True)
    model.n_jobs = 1
    joblib.dump(model, ROOT / "model" / "forest.joblib", compress=("xz", 3))
    (ROOT / "data" / "metrics.json").write_text(json.dumps(metrics, indent=1))
    # A different run for each shift, so they do not share the same minutes before the fault.
    cases = {
        f"shift{number}": (tests if fault else healthy)[fault, 10 + number]
        for number, fault in enumerate(SHIFTS, start=1)
    }
    np.savez_compressed(ROOT / "data" / "cases.npz", mean=mean, std=std, **cases)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
