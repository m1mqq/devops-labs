import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import train  # noqa: E402

CFG = {"n_estimators": 20, "max_depth": 5, "test_size": 0.25, "seed": 1, "label_noise": 0.0}


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    out = tmp_path_factory.mktemp("model")
    train.train(str(out), CFG)
    os.environ["MODEL_DIR"] = str(out)
    import app as app_module
    app_module.MODEL_DIR = str(out)
    app_module._bundle = None
    return app_module.app.test_client()


def test_training_produces_good_metrics(tmp_path):
    m = train.train(str(tmp_path), CFG)
    assert (tmp_path / "model.joblib").exists()
    assert m["accuracy"] > 0.9


def test_health(client):
    assert client.get("/health").json["status"] == "ok"


def test_predict_valid(client):
    from sklearn.datasets import load_breast_cancer
    d = load_breast_cancer()
    r = client.post("/predict", json={"features": d.data[0].tolist()})
    assert r.status_code == 200
    assert r.json["prediction"] in ("malignant", "benign")


def test_predict_rejects_bad_input(client):
    assert client.post("/predict", json={"features": [1, 2, 3]}).status_code == 400
