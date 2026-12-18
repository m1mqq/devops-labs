import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mkreport import *

R = "E:/Dev/devops/lr2"
EV = "E:/Dev/devops/evidence/lr2"
OUT = sys.argv[1]

d = new_doc()
title_page(d, 2, "Використання оркестраторів для автоматизації процесів підготовки проєкту до релізу")
pagenum(d)

h1(d, "1. Опис розгорнутих застосунків")
para(d, "У кластері Kubernetes розгорнуто застосунок Student Deadlines із практичного проєкту № 1: REST-сервіс обліку "
        "навчальних завдань (Flask/gunicorn) та сервер БД PostgreSQL. Це два клієнт-серверні застосунки в різних "
        "образах і в різних Deployment, які взаємодіють через сервіс Kubernetes.")
bullets(d, [
    "api — REST API: список, додавання, позначення виконаним і видалення завдань, перевірка /health. Працює у двох репліках.",
    "postgres — сервер БД; файли даних зберігаються на PersistentVolume.",
    "log-sidecar — под із двома контейнерами (writer і reader), що демонструє обмін даними через том emptyDir.",
    "producer та consumer — два окремих Deployment, що обмінюються даними (імітація кешу) через том hostPath на рівні вузла.",
])
para(d, "Варіанти використання: клієнт надсилає HTTP-запит на Ingress або NodePort, запит потрапляє на одну з реплік api, "
        "яка звертається до PostgreSQL за іменем сервісу postgres.")

h1(d, "2. Підготовка середовища")
para(d, "Контейнеризатор: Docker Desktop (WSL2-бекенд). Оркестратор: Kubernetes, розгорнутий інструментом kind "
        "(Kubernetes in Docker, версія вузла v1.32.2); керування — kubectl. Кластер складається з одного вузла "
        "(control-plane), який виконує і робочі навантаження. Конфігурація кластера (kind-config.yaml) мітить вузол "
        "ingress-ready=true і прокидує порти: 80 → localhost:8081 (Ingress) та 30080 → localhost:30080 (NodePort).")
file_listing(d, f"{R}/kind-config.yaml", "kind-config.yaml")

h1(d, "3. Послідовність конфігурування та запуску об’єктів")
para(d, "Усі кроки автоматизовано скриптом k8s-deploy.sh (розділ 7). Скрипт: 1) створює кластер kind; 2) збирає образ "
        "deadlines-api:1.0 з Dockerfile проєкту № 1 і завантажує його у вузол (kind load); 3) встановлює Ingress-контролер "
        "NGINX та metrics-server; 4) застосовує маніфести; 5) чекає готовності Deployment-ів; 6) виконує смоук-тест через "
        "NodePort та Ingress.")
code(d, "./k8s-deploy.sh up      # створити кластер і розгорнути все\n./k8s-deploy.sh down    # видалити кластер")
terminal(d, f"{EV}/01_deploy.txt", "Вивід скрипта розгортання (скорочено до ключових рядків):")
h2(d, "3.1. Запущені об’єкти та ресурси")
para(d, "Команди kubectl показують усі поди, деплої, репліки (ReplicaSet), сервіси, ingress, PV/PVC, ConfigMap і Secret, "
        "а також контейнери в подах. У ReplicaSet видно стару й нову ревізії api та consumer: після першого розгортання "
        "маніфести було виправлено (див. розділ 6) і застосовано повторно.")
terminal(d, f"{EV}/02_get_all.txt", "Ресурси кластера:")
para(d, "Споживання ресурсів (metrics-server):")
terminal(d, f"{EV}/03_top.txt")

h1(d, "4. Налаштування взаємодії розгорнутих образів")
bullets(d, [
    "Deployment api (2 репліки) і Deployment postgres — окремі Deployment з окремими образами та подами.",
    "Сервіс postgres типу ClusterIP дає стабільне ім’я та адресу БД всередині кластера; api підключається до нього за "
    "іменем postgres:5432. Список endpoint-ів сервісу показано нижче.",
    "Параметри підключення беруться з ConfigMap (хост, порт, ім’я БД, користувач) і Secret (пароль). Змінна "
    "DATABASE_URL збирається в маніфесті підстановкою $(DB_USER) тощо.",
    "Сервіс api типу NodePort (порт 30080) публікує API ззовні; Ingress (клас nginx, хост deadlines.localtest.me) "
    "маршрутизує HTTP-трафік через Ingress-контролер на сервіс api. Усередині кластера NodePort-сервіс також діє як ClusterIP, "
    "розподіляючи запити між репліками.",
    "Проби: startupProbe, readinessProbe та livenessProbe на /health; у postgres — readinessProbe через pg_isready.",
    "Обмеження ресурсів (requests/limits) задано для всіх основних контейнерів.",
])
terminal(d, f"{EV}/05_interaction_persistence.txt", "Перевірка взаємодії (api → postgres), доступу через NodePort і Ingress та збереження даних після видалення пода БД:")
figure(d, f"{EV}/06_ingress_browser.png", "Рис. 1. Відповідь API в браузері через Ingress (http://deadlines.localtest.me:8081/deadlines)", 15.5)

h1(d, "5. Томи: emptyDir, hostPath, PersistentVolume та PersistentVolumeClaim")
bullets(d, [
    "emptyDir — под log-sidecar: контейнер writer додає рядки до /logs/app.log, контейнер reader того ж пода читає цей файл і виводить його в логи.",
    "hostPath — PersistentVolume pg-pv вказує на каталог /var/local-data/pg на вузлі; PersistentVolumeClaim pg-pvc прив’язується до нього, і PostgreSQL зберігає дані там. Після видалення пода БД дані збереглися.",
    "hostPath у подах — Deployment producer пише файл cache.txt у каталог вузла /var/local-data/shared, Deployment consumer (інший под) читає той самий файл. Це відповідає сценарію обміну кешем між подами.",
    "ConfigMap і Secret — конфігурація та пароль БД винесені з образів і маніфестів подів.",
])
terminal(d, f"{EV}/04_volumes.txt", "Обмін даними через emptyDir і hostPath:")

h1(d, "6. Виявлені проблеми та їх виправлення")
para(d, "Під час першого розгортання kubectl get pods показав по 2 перезапуски в подів api та consumer.")
bullets(d, [
    "api: livenessProbe спрацьовувала, поки застосунок ще чекав готовності PostgreSQL (init_db повторює підключення). Виправлення — додано startupProbe з запасом у 150 с, readiness/liveness тепер починаються після успішного старту.",
    "consumer: том змонтовано лише для читання, а команда намагалася створити файл через touch, і tail завершувався, якщо producer ще не створив файл. Виправлення — контейнер чекає появи файлу в циклі until [ -f ... ].",
])
para(d, "Після виправлень маніфести застосовано повторно (kubectl apply -f k8s/), нові поди працюють без перезапусків (колонка RESTARTS = 0).")

h1(d, "7. Лістинг конфігурацій і скриптів")
for f, c in (("00-namespace.yaml", None), ("01-config.yaml", None), ("02-storage.yaml", None),
             ("03-postgres.yaml", None), ("04-api.yaml", None), ("05-volumes-demo.yaml", None)):
    file_listing(d, f"{R}/k8s/{f}", f"k8s/{f}")
file_listing(d, f"{R}/k8s-deploy.sh", "k8s-deploy.sh (скрипт запуску всіх налаштувань на оркестраторі)")

h1(d, "8. CI/CD для запуску скрипта")
para(d, "Для автоматичного запуску розгортання підготовлено workflow GitHub Actions: на подію push/pull request він створює "
        "кластер kind (helm/kind-action), запускає k8s-deploy.sh, виводить стан ресурсів і перевіряє відповіді API через "
        "NodePort та Ingress. Результат запуску workflow на GitHub наведено за посиланням, яке додано коментарем до роботи на DL.")
file_listing(d, "E:/Dev/devops/.github/workflows/lr2-k8s.yaml", ".github/workflows/lr2-k8s.yaml")

h1(d, "Висновки")
para(d, "У роботі розгорнуто локальний кластер Kubernetes (kind), у ньому запущено два застосунки в різних Deployment, "
        "налагоджено взаємодію через Service, Ingress і NodePort, використано ConfigMap, Secret, PV/PVC, emptyDir і hostPath. "
        "Перевірено, що дані БД переживають видалення пода. Процес розгортання автоматизовано скриптом і workflow CI/CD. "
        "Усі конфігурації розміщено в репозиторії GitHub.")
d.save(OUT)
print("saved", OUT)
