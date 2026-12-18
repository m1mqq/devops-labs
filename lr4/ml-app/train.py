"""Навчання моделі (етап CT): класифікація пухлин (набір breast_cancer зі scikit-learn).

Використання: python train.py --out /model [--config config.json]
Результат у каталозі --out: model.joblib та metrics.json.
Параметри навчання беруться з config.json, тому зміна параметрів чи даних
у pull request змінює результат (і метрику, яку перевіряє quality gate).
"""
import argparse
import json
import os
import time

import joblib
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split


def train(out_dir, cfg):
    data = load_breast_cancer()
    X_tr, X_te, y_tr, y_te = train_test_split(
        data.data, data.target, test_size=cfg["test_size"],
        random_state=cfg["seed"], stratify=data.target)

    noise = float(cfg.get("label_noise", 0.0))
    if noise > 0:  # імітація «зіпсованих» даних: частину міток навчальної вибірки змінено
        rng = np.random.default_rng(cfg["seed"])
        flip = rng.random(len(y_tr)) < noise
        y_tr = np.where(flip, 1 - y_tr, y_tr)

    model = RandomForestClassifier(
        n_estimators=cfg["n_estimators"], max_depth=cfg["max_depth"],
        random_state=cfg["seed"], n_jobs=1)
    model.fit(X_tr, y_tr)
    pred = model.predict(X_te)

    metrics = {
        "accuracy": round(float(accuracy_score(y_te, pred)), 4),
        "f1": round(float(f1_score(y_te, pred)), 4),
        "n_train": int(len(y_tr)),
        "n_test": int(len(y_te)),
        "config": cfg,
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    os.makedirs(out_dir, exist_ok=True)
    joblib.dump({"model": model, "feature_names": list(data.feature_names),
                 "target_names": list(data.target_names)},
                os.path.join(out_dir, "model.joblib"))
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default="config.json")
    a = ap.parse_args()
    with open(a.config, encoding="utf-8") as f:
        cfg = json.load(f)
    m = train(a.out, cfg)
    print(json.dumps({k: m[k] for k in ("accuracy", "f1", "n_train", "n_test")}))
