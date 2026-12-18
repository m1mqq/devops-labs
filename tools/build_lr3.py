import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mkreport import *

R = "E:/Dev/devops/lr3"
EV = "E:/Dev/devops/evidence/lr3"
OUT = sys.argv[1]

d = new_doc()
title_page(d, 3, "Kubeflow Pipelines: розгортання та MLOps-пайплайн")
pagenum(d)

h1(d, "1. Мета та обсяг роботи")
para(d, "Мета — розгорнути локально компонент Kubeflow для оркестрації ML-процесів і запустити на ньому простий MLOps-пайплайн "
        "(підготовка даних → навчання → оцінка) із журналами та виводом kubectl.")
para(d, "Важливе уточнення щодо обсягу. Повний дистрибутив Kubeflow (Istio, Dex, Notebooks, KServe, Katib тощо) вимагає близько "
        "16 ГБ ОЗП і 8 ядер, а на комп’ютері виконавця Docker має 8 ГБ. Тому розгорнуто Kubeflow Pipelines (KFP) у standalone-режимі — "
        "це оркестратор ML-пайплайнів, який входить до складу Kubeflow і є його центральним компонентом для MLOps. Кластер "
        "ArgoCD з deployKF (вимога 90+ балів) у цій роботі не розгортався.")

h1(d, "2. Середовище")
bullets(d, [
    "Docker Desktop (WSL2), 8 ГБ ОЗП і 6 ядер для Docker; Kubernetes — kind (окремий кластер kfp, один вузол).",
    "Kubeflow Pipelines 2.15.0 (маніфести kustomize, середовище platform-agnostic); SDK kfp 2.15.0 у віртуальному середовищі Python.",
    "Порт 8888 на хості прокинуто в сервіс ml-pipeline-ui командою kubectl port-forward.",
])
file_listing(d, f"{R}/kind-kfp.yaml", "kind-kfp.yaml")
code(d, "kind create cluster --config kind-kfp.yaml\n"
        "V=2.15.0\n"
        "kubectl apply -k \"github.com/kubeflow/pipelines/manifests/kustomize/cluster-scoped-resources?ref=$V\"\n"
        "kubectl wait --for condition=established --timeout=90s crd/applications.app.k8s.io\n"
        "kubectl apply -k \"github.com/kubeflow/pipelines/manifests/kustomize/env/platform-agnostic?ref=$V\"\n"
        "kubectl -n kubeflow port-forward svc/ml-pipeline-ui 8888:80")

h1(d, "3. Розгорнуті компоненти")
para(d, "У просторі імен kubeflow працюють API-сервер (ml-pipeline), UI, workflow-controller (Argo), MySQL, SeaweedFS (сховище артефактів), "
        "сервіс метаданих (metadata-grpc, envoy, writer), планувальник періодичних запусків (scheduledworkflow), кеш-сервер та інші.")
terminal(d, f"{EV}/01_cluster.txt", "Стан кластера:")

h1(d, "4. MLOps-пайплайн")
para(d, "Пайплайн описано на Python за допомогою kfp SDK і скомпільовано в YAML. Три компоненти запускаються окремими подами "
        "(образ python:3.12-slim, залежності встановлюються на старті):")
bullets(d, [
    "prepare_data — завантажує набір breast_cancer, ділить на train/test (параметр test_size) і зберігає два Dataset-артефакти;",
    "train_model — навчає RandomForest (параметр n_estimators), зберігає Model-артефакт;",
    "evaluate — завантажує модель, рахує accuracy та f1 на тестових даних і логує їх як Metrics.",
])
para(d, "Артефакти між кроками передаються через сховище KFP (SeaweedFS), а метадані — через ML Metadata.")
file_listing(d, f"{R}/pipeline.py", "pipeline.py")
file_listing(d, f"{R}/run_pipeline.py", "run_pipeline.py (запуск через SDK)")

h1(d, "5. Запуск пайплайна та результати")
terminal(d, f"{EV}/03_run_status.txt", "Статус запуску (клієнт SDK):")
terminal(d, f"{EV}/02_steps_logs.txt", "Поди кроків пайплайна (kubectl get pods) та службові логи:")
terminal(d, f"{EV}/04_component_output.txt", "Вивід самого коду компонентів:")
para(d, "Accuracy моделі на тестовій вибірці — 0,958 (f1 = 0,967), що збігається з результатом тієї самої моделі у проєкті № 4.")
figure(d, f"{EV}/05_ui_run.png", "Рис. 1. Граф запуску breast-cancer-run-1 у Kubeflow UI: усі кроки виконано успішно", 15.5)
figure(d, f"{EV}/06_ui_runs.png", "Рис. 2. Список запусків у Kubeflow UI", 15.5)

h1(d, "6. Recurring Run — періодичне перенавчання (CT)")
para(d, "Для безперервного навчання створено Recurring Run, який кожні 5 хвилин запускає той самий пайплайн (із 150 деревами) без втручання людини.")
file_listing(d, f"{R}/recurring.py", "recurring.py")
terminal(d, f"{EV}/07_recurring_created.txt")
terminal(d, f"{EV}/08_recurring_runs.txt", "Запуски, створені планувальником:")
para(d, "Нюанси цих запусків (наведено без прикрас). Кластер перед тим був зупинений і запущений знову, тому перші два запуски "
        "(…-1 та …-2) завершились помилкою: сервіс метаданих metadata-grpc ще не піднявся (у логу драйвера «Unavailable» під час GetContextByTypeAndName). "
        "Після його перезапуску запуск …-3 «завис» на кроці підключення до кеш-ендпоінта ml-pipeline:8887; я перезапустив ml-pipeline і видалив цей workflow, "
        "тому в списку SDK він досі показаний як RUNNING. Наступний запуск за розкладом, …-4, пройшов повністю (Succeeded) без втручання; запуск …-5 було "
        "розпочато вже під час збору матеріалів, після чого Recurring Run вимкнено командою disable_recurring_run.")
figure(d, f"{EV}/09_ui_recurring.png", "Рис. 3. Recurring Run у Kubeflow UI", 15.5)

h1(d, "7. Споживання ресурсів")
terminal(d, f"{EV}/10_resources.txt", "docker stats вузла kind з Kubeflow Pipelines:")

h1(d, "8. Виявлені проблеми та їх виправлення")
bullets(d, [
    "Перша спроба — KFP 2.2.0: образи gcr.io/ml-pipeline (frontend, minio) більше недоступні в реєстрі («not found»), а образ MySQL з gcr.io завантажувався понад 15 хвилин. Кластер видалено й створено заново з KFP 2.15.0, образи якого розміщені на ghcr.io і Docker Hub; SDK оновлено до тієї ж версії.",
    "Под metadata-grpc після старту повторно падав (CrashLoopBackOff, помилка підключення до MySQL). Після перезапуску MySQL (rollout) і самого metadata-grpc він став Ready; metadata-writer також перезапущено. Імовірна причина — старт до готовності БД.",
    "Під час першого запуску кілька подів (ml-pipeline, scheduledworkflow) мали по 2–5 перезапусків, поки не піднялась БД; після цього система працювала стабільно.",
])

h1(d, "Висновки")
para(d, "Локально розгорнуто Kubeflow Pipelines на кластері kind, написано й запущено MLOps-пайплайн із трьох кроків, артефакти й метрики "
        "зберігаються та відображаються в UI. Налаштовано періодичне перенавчання через Recurring Run. Повний Kubeflow з ArgoCD та deployKF "
        "не розгортався через обмеження пам’яті (8 ГБ для Docker); відтворити це можна на машині з 16 ГБ ОЗП тими самими методами.")
d.save(OUT)
print("saved", OUT)
