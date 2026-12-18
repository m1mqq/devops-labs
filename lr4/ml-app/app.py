"""Сервіс prediction'у: HTTP API навколо навченої моделі."""
import json
import os

import joblib
import numpy as np
from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False
MODEL_DIR = os.environ.get("MODEL_DIR", "/model")
_bundle = None


def bundle():
    global _bundle
    if _bundle is None:
        _bundle = joblib.load(os.path.join(MODEL_DIR, "model.joblib"))
    return _bundle


@app.get("/health")
def health():
    try:
        bundle()
        return jsonify(status="ok")
    except Exception as exc:
        return jsonify(status="no-model", detail=str(exc)), 503


@app.get("/model-info")
def model_info():
    with open(os.path.join(MODEL_DIR, "metrics.json"), encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.post("/predict")
def predict():
    data = request.get_json(silent=True) or {}
    feats = data.get("features")
    b = bundle()
    if not isinstance(feats, list) or len(feats) != len(b["feature_names"]):
        return jsonify(error=f"'features' має містити {len(b['feature_names'])} чисел"), 400
    x = np.asarray(feats, dtype=float).reshape(1, -1)
    cls = int(b["model"].predict(x)[0])
    prob = float(b["model"].predict_proba(x)[0][cls])
    return jsonify(prediction=b["target_names"][cls], **{"class": cls}, probability=round(prob, 4))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
