import sys, os, re, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from mkreport import *

R = "E:/Dev/devops/lr4"
EV = "E:/Dev/devops/evidence/lr4"
OUT = sys.argv[1]
TMP = tempfile.mkdtemp()
NOISE = re.compile(r"^(Collecting|  Downloading|Downloading|  Using cached|Using cached|Requirement already|Step \d|---> |Removed intermediate|Digest:|DEPRECATED|            Install the|            https://docs|Sending build|Status:|Pulling from|\s+Installing|Installing collected|WARNING: Running pip|\[notice\]|Successfully installed|Fetching|using GIT|Cloning|\+ cat )|^ --->|^\S+: Pulling|Pull complete|Already exists|Extracting|Waiting|Download complete|Verifying|Pulling fs layer")

def cond(name, head=None, tail=None):
    with open(f"{EV}/{name}", encoding="utf-8") as f:
        lines = [re.sub(r"\x1b\[[0-9;]*m", "", l.rstrip()) for l in f]
    lines = [l for l in lines if "eta 0:00" not in l and "WARNING: Running pip" not in l and "recommended to use a virtual" not in l and "user-action option" not in l and "behaviour with the system" not in l]
    out = [re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", l) for l in lines if not NOISE.search(l)]
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write("\n".join(out))
    return p

d = new_doc()
title_page(d, 4, "Автоматизація CI/CD/CT для проєкту з машинного навчання (Gitea, Jenkins, Docker)")
pagenum(d)

h1(d, "1. Мета та схема процесу")
para(d, "Мета проєкту — побудувати конвеєр, який автоматично запускається на pull request і проходить етапи CI (збірка та "
        "тести), CT (continuous training — повторне навчання моделі), перевірка якості моделі та CD (розгортання нової "
        "версії сервісу з перевіркою передбачення). Конвеєр стартує лише за подією від репозиторію, вручну його не запускають.")
code(d, "Pull Request у Gitea ──webhook──▶ Jenkins (Multibranch/Organization Folder)\n"
        "   │\n"
        "   ├─ CI  : docker build + pytest у контейнері\n"
        "   ├─ CT  : train.py у контейнері → model.joblib + metrics.json у каталог хоста models/<PR>-<збірка>/\n"
        "   ├─ Gate: check_quality.py — accuracy ≥ 0.93, інакше pipeline зупиняється\n"
        "   └─ CD  : зупинка старого контейнера, запуск нового з моделлю (:ro), перевірка /health, /predict, /model-info",
     size=9)

h1(d, "2. Застосунок: сервіс класифікації")
para(d, "Як ML-задачу обрано класифікацію пухлин (набір breast_cancer зі scikit-learn, 569 зразків, 30 ознак) моделлю "
        "RandomForest. Репозиторій ml-app містить код навчання, перевірку якості, HTTP-сервіс і тести:")
bullets(d, [
    "config.json — гіперпараметри (кількість дерев, частка тестової вибірки, seed, частка зашумлених міток label_noise);",
    "train.py — навчання, запис model.joblib і metrics.json (accuracy, f1, кількість зразків, конфігурація, час);",
    "check_quality.py — quality gate: читає metrics.json і завершується з кодом 1, якщо accuracy нижча за поріг MIN_ACCURACY;",
    "app.py — Flask-сервіс: GET /health, GET /model-info, POST /predict (30 ознак → клас і ймовірність); модель читає з каталогу /model;",
    "tests/test_app.py — чотири pytest-тести сервісу; Dockerfile — образ на python:3.12-slim.",
])
para(d, "Модель не «запікається» в образ, а монтується в контейнер лише для читання. Тому образ збирається один раз, а модель "
        "кожної збірки лежить у власному підкаталозі на хості: models/<гілка>-<номер збірки>/.")
file_listing(d, f"{R}/ml-app/config.json", "config.json")
file_listing(d, f"{R}/ml-app/train.py", "train.py")
file_listing(d, f"{R}/ml-app/check_quality.py", "check_quality.py")
file_listing(d, f"{R}/ml-app/Dockerfile", "Dockerfile")

h2(d, "2.1. Вибір порогу якості")
para(d, "Базова модель дає accuracy = 0,958 (f1 = 0,967). Щоб обрати поріг і знайти реалістичну «погану» зміну, навчання "
        "запускалося з різною часткою випадково змінених міток навчальної вибірки (label_noise); перевірка проводилась на "
        "чистих тестових даних:")
terminal(d, f"{EV}/00_noise_levels.txt")
para(d, "Поріг 0,93 лежить між чистою моделлю (0,958) і моделлю з 20 % шуму (0,916), тому звичайні невеликі зміни "
        "гіперпараметрів його проходять, а деградація даних — ні.")

h1(d, "3. Інфраструктура: Gitea та Jenkins у контейнерах")
para(d, "Обидва сервіси запущено через docker compose в одній мережі ci. Gitea (git-сервер) доступна на порту 3000, Jenkins — "
        "на 8080. Jenkins збирається з власного образу: базовий jenkins/jenkins:lts, до якого додано docker-cli і плагіни "
        "gitea, workflow-aggregator, git, configuration-as-code. Jenkins отримує доступ до Docker-демона хоста через "
        "змонтований /var/run/docker.sock, тому всі кроки конвеєра (збірка, навчання, розгортання) виконуються контейнерами "
        "поруч із Jenkins, а не всередині нього. Каталог моделей на хості змонтовано в Jenkins за тим самим шляхом, "
        "що бачить Docker-демон, щоб -v у docker run вказував на одне й те саме місце.")
file_listing(d, f"{R}/ci/docker-compose.yaml", "docker-compose.yaml")
file_listing(d, f"{R}/ci/jenkins/Dockerfile", "jenkins/Dockerfile")
file_listing(d, f"{R}/ci/jenkins/casc.yaml", "jenkins/casc.yaml (Jenkins Configuration as Code)")
para(d, "Паролі та токен доступу не зберігаються в репозиторії: вони передаються через файл .env (його немає в Git) і підставляються "
        "в casc.yaml змінними середовища. Для навчального стенду Jenkins працює від root, щоб мати доступ до docker.sock.")

h2(d, "3.1. Налаштування Gitea та інтеграції")
bullets(d, [
    "У Gitea створено користувача devops (власник репозиторію), користувача jenkins-bot з токеном доступу та репозиторій ml-app.",
    "Змінна GITEA__webhook__ALLOWED_HOST_LIST дозволяє Gitea надсилати webhook на адреси приватної мережі (інакше доставку блокує політика egress, див. розділ 7).",
    "У Jenkins створено Organization Folder «devops-gitea» з джерелом Gitea (http://gitea:3000, власник devops). Увімкнено лише виявлення pull request (OriginPullRequestDiscoveryTrait); збірка гілок і тегів вимкнена, тому конвеєр працює тільки на PR.",
    "Webhook у репозиторії ml-app: URL http://jenkins:8080/gitea-webhook/post, події pull_request і pull_request_sync, формат JSON.",
    "Jenkins повідомляє Gitea про статус збірки (pending/success/failure); він відображається в самому pull request.",
])
file_listing(d, f"{R}/ci/jenkins/org-folder.xml", "jenkins/org-folder.xml (конфігурація Organization Folder)")
terminal(d, f"{EV}/01_setup.txt", "Сервіси та webhook:")

h1(d, "4. Jenkinsfile")
para(d, "Конвеєр описано декларативним Jenkinsfile у репозиторії. Змінна MODEL_DIR формується з імені гілки (для PR — PR-N) і "
        "номера збірки, тому моделі різних збірок не перетираються.")
file_listing(d, f"{R}/ml-app/Jenkinsfile", "Jenkinsfile")

h1(d, "5. Сценарій 1: хороший pull request (проходить усі етапи)")
para(d, "Створено гілку feature/more-trees, у якій кількість дерев збільшено зі 100 до 200 (config.json), і відкрито PR #1 до main. "
        "Подія pull_request/pull_request_sync надіслала webhook у Jenkins, який сам створив і запустив збірку PR-1. "
        "Нижче наведено журнал збірки з Jenkins (скорочено: прибрано рядки завантаження пакетів і шарів образу).")
terminal(d, cond("03_pr1_build_log.txt"), "Журнал збірки PR-1 #2:")
para(d, "Quality gate пройдено (accuracy 0,958 ≥ 0,93), після чого CD запустив контейнер ml-app з моделлю цієї збірки та "
        "перевірив передбачення запитом до працюючого сервісу.")
figure(d, f"{EV}/06_gitea_pr1.png", "Рис. 1. Pull request #1 у Gitea зі статусом перевірки Jenkins", 15.5)

h1(d, "6. Сценарій 2: поганий pull request (quality gate зупиняє розгортання)")
para(d, "Друга гілка feature/noisy-labels імітує деградацію даних: у config.json label_noise змінено з 0,0 на 0,3, тобто "
        "30 % міток навчальної вибірки випадково змінено. Це типова ситуація для CT — код сам по собі не зламано, "
        "тести проходять, але навчена модель стала гіршою. Pull request #2 запустив збірку PR-2.")
terminal(d, cond("04_pr2_build_log.txt"), "Журнал збірки PR-2 #1:")
para(d, "Етапи CI і CT виконано, accuracy нової моделі = 0,8462 < 0,93, тому етап «Quality gate» завершився помилкою, а етап CD "
        "пропущено. Контейнер, що вже працював (модель з PR-1), не зачіпається: нова версія не розгортається, стара продовжує "
        "обслуговувати запити.")
figure(d, f"{EV}/06_gitea_pr2.png", "Рис. 2. Pull request #2: перевірка Jenkins завершилась помилкою (quality gate)", 15.5)

h1(d, "7. Стан після двох збірок")
terminal(d, f"{EV}/05_docker_ps_models.txt", "Контейнери та каталоги моделей на хості (E:\\Dev\\devops\\models):")
para(d, "Видно, що працює саме ml-app:PR-1-2 (хороша модель), а в каталозі моделей збережено обидві збірки: PR-1-2 (accuracy 0,958) "
        "і PR-2-1 (accuracy 0,8462), тобто для відхиленої моделі залишаються артефакти для розбору.")
h2(d, "7.1. Історія доставки webhook")
terminal(d, f"{EV}/02_webhook_deliveries.txt", "Таблиця hook_task у базі Gitea (is_succeed = 1 — доставлено й прийнято Jenkins):")
para(d, "Перша доставка (id 1) мала is_succeed = 0: Gitea за замовчуванням не відправляє webhook на адреси приватної мережі, у журналі було "
        "«denied by egress policy». Після зміни ALLOWED_HOST_LIST і перезапуску Gitea усі наступні доставки (події pull_request і "
        "pull_request_sync) пройшли успішно, і збірки запускалися автоматично.")

h1(d, "8. Виявлені проблеми та їх виправлення")
bullets(d, [
    "Webhook не доходив до Jenkins — політика Gitea для приватних адрес; виправлено через ALLOWED_HOST_LIST.",
    "На першій збірці крок docker build завершився кодом 127: у образі Jenkins не було docker-cli (пакет docker.io поставився, але виконуваного файла в PATH не було). Образ перебудовано з пакетом docker-cli.",
    "Webhook доставлявся (код 200), але збірка після оновлення PR не стартувала, поки ROOT_URL Gitea був http://localhost:3000, а в Jenkins сервер зареєстровано як http://gitea:3000. Після зміни ROOT_URL і DOMAIN на gitea збірки почали запускатися автоматично (найімовірніше, Jenkins зіставляє репозиторій з події за адресою сервера).",
    "Для щойно відкритого PR #2 завдання в Jenkins з’явилося не від події pull_request, а після наступного коміту в гілку (подія pull_request_sync), тому в гілку feature/noisy-labels додано ще один коміт.",
])

h1(d, "9. CI на GitHub Actions")
para(d, "Для варіанта з GitHub підготовлено workflow, що запускається лише на pull_request: збирає образ, запускає тести, навчає модель і "
        "перевіряє якість тим самим check_quality.py. Результат запуску на GitHub наведено за посиланням, яке додано коментарем до роботи на DL.")
file_listing(d, "E:/Dev/devops/.github/workflows/lr4-ci.yaml", ".github/workflows/lr4-ci.yaml")

h1(d, "Висновки")
para(d, "Побудовано конвеєр CI/CT/CD на Gitea і Jenkins у контейнерах. Pull request автоматично запускає збірку через webhook; "
        "модель навчається в контейнері, зберігається в окремий підкаталог хоста для кожної збірки і перевіряється порогом якості. "
        "На прикладі двох PR показано обидва шляхи: хороша зміна розгортається і проходить перевірку передбачення, погана зміна "
        "(зашумлені дані) відхиляється quality gate, а попередня версія продовжує працювати. Усі файли — у репозиторії GitHub.")
d.save(OUT)
print("saved", OUT)
