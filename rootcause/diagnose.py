"""Load the trained model and explain its call on one recorded shift."""

import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import shap

from rootcause.features import MINUTES_PER_SAMPLE, WINDOW, call, features, windows
from rootcause.process import EQUIPMENT, FAULTS, SENSORS, SHIFTS

ROOT = Path(__file__).resolve().parent.parent
ENDS = range(WINDOW, 961, 5)

metrics = json.loads((ROOT / "data" / "metrics.json").read_text())
_cases = np.load(ROOT / "data" / "cases.npz")
MEAN, STD = _cases["mean"], _cases["std"]


@lru_cache(maxsize=1)
def model():
    return joblib.load(ROOT / "model" / "forest.joblib")


@lru_cache(maxsize=1)
def explainer():
    return shap.TreeExplainer(model())


def run_of(shift: int) -> np.ndarray:
    if not 1 <= shift <= len(SHIFTS):
        raise KeyError(shift)
    return _cases[f"shift{shift}"]


def ranked(probabilities: np.ndarray) -> list[dict]:
    classes = model().classes_
    order = np.argsort(probabilities)[::-1][:3]
    return [
        {"fault": int(classes[i]), "name": FAULTS[int(classes[i])][0], "p": round(float(probabilities[i]), 3)}
        for i in order
    ]


@lru_cache(maxsize=len(SHIFTS))
def shift_view(shift: int) -> dict:
    run = run_of(shift)
    probabilities = model().predict_proba(windows(run, ENDS, MEAN, STD))
    calls = call(probabilities, model().classes_, metrics["threshold"])
    z = (run - MEAN) / STD
    return {
        "shift": shift,
        "minutes_per_sample": MINUTES_PER_SAMPLE,
        "checks": [
            {"sample": end, "call": int(named), "top": ranked(p)}
            for end, named, p in zip(ENDS, calls, probabilities, strict=True)
        ],
        # Standard deviations from normal, one list per sensor, every other sample.
        "z": np.round(z[::2].T, 2).tolist(),
        "latest": np.round(run[::2].T.astype(float), 3).tolist(),
    }


def why(shift: int, sample: int) -> dict:
    """What pushed the model towards its leading fault at this moment, using SHAP values."""
    run = run_of(shift)
    if sample not in ENDS:
        raise KeyError(sample)
    x = features(run[sample - WINDOW : sample], MEAN, STD)
    classes = model().classes_
    probabilities = model().predict_proba(x[None])[0]
    named = int(call(probabilities[None], classes, metrics["threshold"])[0])
    faults = np.where(classes != 0)[0]
    leading = int(faults[probabilities[faults].argmax()])
    values = explainer().shap_values(x[None], check_additivity=False)[0, :, leading]
    # A sensor has two features: where its hourly average sits, and how much it moved.
    pushed = np.clip(values.reshape(2, len(SENSORS)).sum(axis=0), 0, None)
    total = pushed.sum() or 1.0
    blame = {key: 0.0 for key in EQUIPMENT}
    for sensor, value in zip(SENSORS, pushed, strict=True):
        blame[sensor["equipment"]] += float(value / total)
    z = x[: len(SENSORS)]
    evidence = [
        {
            "sensor": int(i),
            "share": round(float(pushed[i] / total), 3),
            "z": round(float(z[i]), 1),
            "swing": round(float(x[len(SENSORS) + i]), 1),
        }
        for i in np.argsort(pushed)[::-1][:5]
    ]
    return {
        "call": named,
        "name": FAULTS[named][0],
        "check": FAULTS[named][1],
        "confidence": round(float(probabilities[list(classes).index(named)]), 3),
        "blame": {key: round(value, 3) for key, value in blame.items()} if named else {},
        "evidence": evidence if named else [],
    }


def answer(shift: int) -> dict:
    run_of(shift)
    fault = SHIFTS[shift - 1]
    return {
        "fault": fault,
        "name": FAULTS[fault][0],
        "covered": fault == 0 or fault in model().classes_,
        # The testing runs switch their disturbance on after sample 160.
        "onset_sample": None if fault == 0 else 160,
    }
