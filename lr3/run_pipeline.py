import time, kfp
c = kfp.Client(host="http://localhost:8888")
run = c.create_run_from_pipeline_package("breast_cancer_pipeline.yaml",
        arguments={"test_size": 0.25, "n_estimators": 100}, run_name="breast-cancer-run-1",
        experiment_name="mlops-lab3")
print("run_id:", run.run_id)
for _ in range(90):
    r = c.get_run(run.run_id)
    print(time.strftime("%H:%M:%S"), r.state)
    if r.state in ("SUCCEEDED", "FAILED", "CANCELED"): break
    time.sleep(20)
