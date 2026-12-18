import kfp
c = kfp.Client(host="http://localhost:8888")
exp = c.get_experiment(experiment_name="mlops-lab3")
job = c.create_recurring_run(experiment_id=exp.experiment_id, job_name="retrain-every-5-min",
        interval_second=300, pipeline_package_path="breast_cancer_pipeline.yaml",
        params={"test_size": 0.25, "n_estimators": 150}, max_concurrency=1,
        description="Періодичне перенавчання моделі (Continuous Training)")
print("recurring run:", job.recurring_run_id, job.status)
