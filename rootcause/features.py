"""Turn the last hour of sensor readings into what the model looks at."""

import numpy as np

WINDOW = 20  # samples, one every 3 minutes
MINUTES_PER_SAMPLE = 3


def features(window: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    """For each sensor: how far the hour's average and spread sit from normal."""
    z = (window - mean) / std
    return np.concatenate([z.mean(axis=0), z.std(axis=0)]).astype(np.float32)


def windows(run: np.ndarray, ends: range, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    return np.stack([features(run[end - WINDOW : end], mean, std) for end in ends])


def call(probabilities: np.ndarray, classes: np.ndarray, threshold: float) -> np.ndarray:
    """The fault the model is willing to name for each row, or 0 (normal) if none clears the bar."""
    faults = probabilities[:, classes != 0]
    named = classes[classes != 0][faults.argmax(axis=1)]
    return np.where(faults.max(axis=1) > threshold, named, 0)
