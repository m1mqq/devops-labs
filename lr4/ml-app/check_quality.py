"""Quality gate між CT і CD: порівнює accuracy нової моделі з порогом.

Код виходу 0 — модель придатна до розгортання, 1 — pipeline має завершитися помилкою.
"""
import json
import os
import sys

model_dir = sys.argv[1]
threshold = float(os.environ.get("MIN_ACCURACY", "0.93"))
with open(os.path.join(model_dir, "metrics.json"), encoding="utf-8") as f:
    acc = json.load(f)["accuracy"]
print(f"accuracy={acc:.4f} threshold={threshold:.4f}")
if acc < threshold:
    print("QUALITY GATE FAILED: модель гірша за поріг, розгортання скасовано")
    sys.exit(1)
print("QUALITY GATE PASSED")
