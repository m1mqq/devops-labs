"""Простий MLOps-пайплайн для Kubeflow Pipelines: дані -> навчання -> оцінка."""
from kfp import dsl, compiler
from kfp.dsl import Dataset, Input, Metrics, Model, Output

BASE = "python:3.12-slim"


@dsl.component(base_image=BASE, packages_to_install=["scikit-learn==1.5.2", "pandas==2.2.3"])
def prepare_data(test_size: float, train_csv: Output[Dataset], test_csv: Output[Dataset]):
    """Завантажує набір breast_cancer і ділить його на train/test."""
    from sklearn.datasets import load_breast_cancer
    from sklearn.model_selection import train_test_split

    ds = load_breast_cancer(as_frame=True)
    df = ds.frame
    train, test = train_test_split(df, test_size=test_size, random_state=42, stratify=df["target"])
    train.to_csv(train_csv.path, index=False)
    test.to_csv(test_csv.path, index=False)
    print(f"train={len(train)} test={len(test)}")


@dsl.component(base_image=BASE, packages_to_install=["scikit-learn==1.5.2", "pandas==2.2.3", "joblib==1.4.2"])
def train_model(train_csv: Input[Dataset], n_estimators: int, model: Output[Model]):
    """Навчає RandomForest і зберігає модель як артефакт."""
    import joblib
    import pandas as pd
    from sklearn.ensemble import RandomForestClassifier

    df = pd.read_csv(train_csv.path)
    X, y = df.drop(columns=["target"]), df["target"]
    clf = RandomForestClassifier(n_estimators=n_estimators, random_state=42).fit(X, y)
    joblib.dump(clf, model.path)
    print(f"trained on {len(df)} rows, trees={n_estimators}")


@dsl.component(base_image=BASE, packages_to_install=["scikit-learn==1.5.2", "pandas==2.2.3", "joblib==1.4.2"])
def evaluate(test_csv: Input[Dataset], model: Input[Model], metrics: Output[Metrics]) -> float:
    """Оцінює модель на тестовій вибірці та пише метрики."""
    import joblib
    import pandas as pd
    from sklearn.metrics import accuracy_score, f1_score

    df = pd.read_csv(test_csv.path)
    X, y = df.drop(columns=["target"]), df["target"]
    pred = joblib.load(model.path).predict(X)
    acc, f1 = accuracy_score(y, pred), f1_score(y, pred)
    metrics.log_metric("accuracy", round(acc, 4))
    metrics.log_metric("f1", round(f1, 4))
    print(f"accuracy={acc:.4f} f1={f1:.4f}")
    return float(acc)


@dsl.pipeline(name="breast-cancer-mlops", description="Дані -> навчання -> оцінка")
def breast_cancer_pipeline(test_size: float = 0.25, n_estimators: int = 100):
    data = prepare_data(test_size=test_size)
    trained = train_model(train_csv=data.outputs["train_csv"], n_estimators=n_estimators)
    evaluate(test_csv=data.outputs["test_csv"], model=trained.outputs["model"])


if __name__ == "__main__":
    compiler.Compiler().compile(breast_cancer_pipeline, "breast_cancer_pipeline.yaml")
    print("compiled -> breast_cancer_pipeline.yaml")
