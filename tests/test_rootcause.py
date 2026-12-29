import gzip
import struct

import numpy as np
from fastapi.testclient import TestClient

from rootcause.features import call, features
from rootcause.process import FAULTS, SENSORS
from rootcause.server import app
from scripts.rdata import read_frame

client = TestClient(app)


def test_every_sensor_is_described():
    assert len(SENSORS) == 52
    assert sorted(FAULTS) == list(range(21))


def test_features_are_distance_from_normal():
    window = np.array([[12.0, 5.0], [14.0, 5.0]])
    out = features(window, mean=np.array([10.0, 5.0]), std=np.array([2.0, 1.0]))
    assert out.tolist() == [1.5, 0.0, 0.5, 0.0]


def test_a_fault_is_only_named_above_the_alarm_level():
    scores = np.array([[0.8, 0.2, 0.0], [0.3, 0.1, 0.6]])
    assert call(scores, np.array([0, 4, 6]), threshold=0.3).tolist() == [0, 6]


def test_reads_only_the_wanted_rows_of_a_data_frame(tmp_path):
    def integer(*values):
        return b"".join(struct.pack(">i", v) for v in values)

    def real(values):
        return integer(14, len(values)) + np.array(values, dtype=">f8").tobytes()

    body = b"RDX2\nX\n" + integer(2, 0, 0) + integer(1026, 1, 262153, 1) + b"x" + integer(787, 3)
    body += real([0, 1, 1]) + real([1, 1, 2]) + real([7.5, 8.5, 9.5])
    path = tmp_path / "tiny.RData"
    path.write_bytes(gzip.compress(body))
    assert read_frame(path, lambda fault, run: fault == 1).tolist() == [[1, 1, 8.5], [1, 2, 9.5]]


def test_a_lost_feed_is_found_and_blamed_on_the_feed():
    view = client.get("/api/shift/2").json()
    late = view["checks"][120]
    assert late["call"] == 6
    why = client.get(f"/api/shift/2/why?sample={late['sample']}").json()
    assert why["name"] == "A feed lost"
    assert max(why["blame"], key=why["blame"].get) == "feed_a"
    assert client.get("/api/shift/2/answer").json()["fault"] == 6


def test_unknown_shifts_and_times_are_not_found():
    assert client.get("/api/shift/99").status_code == 404
    assert client.get("/api/shift/1/why?sample=7").status_code == 404
