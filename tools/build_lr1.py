import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mkreport import *

R = "E:/Dev/devops/lr1"
EV = "E:/Dev/devops/evidence/lr1"
OUT = sys.argv[1]

d = new_doc()
title_page(d, 1, "Контейнеризація застосунку")
pagenum(d)

h1(d, "1. Опис клієнт-серверного застосунку")
para(d, "Для роботи створено власний застосунок Student Deadlines API: REST-сервіс для обліку навчальних завдань "
        "і термінів їх здавання. Серверна частина написана на Python (Flask, запуск через gunicorn), дані зберігаються "
        "в PostgreSQL. Клієнтом може бути будь-яка програма, що вміє надсилати HTTP-запити: браузер, curl, мобільний "
        "застосунок або інший сервіс.")
para(d, "Призначення: студент веде список завдань за предметами, позначає виконані та бачить найближчі терміни.")
para(d, "Функції (endpoint-и):")
bullets(d, [
    "GET /health — перевірка стану сервісу та з’єднання з БД;",
    "GET /deadlines — список усіх завдань;",
    "POST /deadlines — додавання завдання (поля subject, title, due);",
    "PUT /deadlines/{id}/done — позначити завдання виконаним;",
    "DELETE /deadlines/{id} — видалення завдання.",
])
para(d, "Варіанти використання: додати завдання з терміном; переглянути список перед тижнем здавання; позначити "
        "виконане; видалити помилковий запис. Сервіс працює в двох режимах: без змінної DATABASE_URL використовує "
        "файл SQLite (локальний запуск для розробки), із нею — PostgreSQL (контейнерне середовище).")
para(d, "Склад мультиконтейнерного середовища: api (Flask-застосунок), db (PostgreSQL 16) та pgadmin (веб-інтерфейс "
        "для керування БД). Контейнери об’єднані мережею backend, дані БД та pgAdmin зберігаються в іменованих volume.")

h1(d, "2. Контейнеризація та локальний запуск")
h2(d, "2.1. Запуск застосунку локально (без контейнерів)")
para(d, "Спочатку застосунок перевірено на хості в віртуальному середовищі Python. Без DATABASE_URL він використовує SQLite.")
code(d, "python -m venv .venv\n.venv\\Scripts\\pip install flask==3.0.3\nSQLITE_PATH=local.db PORT=8001 .venv\\Scripts\\python app\\main.py")
terminal(d, f"{EV}/01_local_run.txt", "Результат запитів до локально запущеного застосунку:")

h2(d, "2.2. Створення Docker-образу")
para(d, "Образ будується на python:3.12-slim. Спочатку копіюється й ставиться requirements.txt (щоб шар із залежностями "
        "кешувався), потім код. Сервіс запускається від непривілейованого користувача appuser через gunicorn. У образі "
        "визначено HEALTHCHECK, який опитує /health.")
code(d, "docker build -t deadlines-api .\ndocker run -d --name deadlines-api -p 8000:8000 -e SQLITE_PATH=/tmp/d.db deadlines-api")
para(d, "Повний лістинг Dockerfile наведено в розділі 4.")

h1(d, "3. Розгортання в мультиконтейнерному середовищі")
h2(d, "3.1. Розгортання скриптом deploy.sh")
para(d, "Розгортання автоматизовано bash-скриптом deploy.sh. Він перевіряє наявність docker і curl, виконує "
        "docker compose up -d --build, чекає на готовність API через /health, виконує смоук-тест (POST і GET) та виводить "
        "стан контейнерів. Додаткові режими: down (зупинка, volume лишається), reset (зупинка разом із volume), status.")
code(d, "./deploy.sh up        # розгорнути й запустити\n./deploy.sh status    # стан контейнерів\n./deploy.sh down      # зупинити, дані зберігаються\n./deploy.sh reset     # зупинити й видалити volume")
terminal(d, f"{EV}/02_deploy_up.txt", "Результат запуску ./deploy.sh up:")
terminal(d, f"{EV}/05_docker_ps.txt", "Стан середовища після запуску (docker ps, мережа, volume, вміст таблиці в PostgreSQL):")
figure(d, f"{EV}/06_api_browser.png", "Рис. 1. Відповідь API у браузері на запит GET /deadlines (контейнер api)", 15.5)
figure(d, f"{EV}/07_pgadmin.png", "Рис. 2. Веб-інтерфейс pgAdmin, запущений у контейнері pgadmin (порт 5050)", 15.5)
para(d, "Примітка: перший запуск pgAdmin триває кілька хвилин через ініціалізацію його внутрішньої БД; до цього порт 5050 не відповідає.", italic=True)

h2(d, "3.2. Взаємодія застосунку на хості з БД у контейнері")
para(d, "Порт PostgreSQL опубліковано лише на loopback хоста (127.0.0.1:5433). Застосунок, запущений безпосередньо "
        "на хості, підключається до БД у контейнері й записує дані; контейнерний API бачить той самий запис.")
terminal(d, f"{EV}/04_host_to_container.txt", "Запис із хост-додатку та читання через контейнерний API:")

h2(d, "3.3. Постійне зберігання даних (volume)")
para(d, "Файли PostgreSQL зберігаються в іменованому volume pgdata (каталог /var/lib/postgresql/data у контейнері), "
        "дані pgAdmin — у volume pgadmin-data. Для перевірки контейнери повністю видалено командою docker compose down "
        "і створено заново; дані завдань збереглися.")
terminal(d, f"{EV}/03_persistence.txt", "Перевірка збереження даних після видалення й повторного створення контейнерів:")

h1(d, "4. Лістинг Docker-файлів і опис використаних інструкцій")
file_listing(d, f"{R}/Dockerfile", "Dockerfile")
bullets(d, [
    "FROM python:3.12-slim — базовий образ, мінімальний за розміром;",
    "ENV PYTHONUNBUFFERED=1 — вивід логів без буферизації, щоб docker logs показував їх одразу;",
    "WORKDIR /srv — робочий каталог усередині образу;",
    "COPY requirements.txt + RUN pip install --no-cache-dir — окремий шар залежностей: кешується, поки список пакетів не змінився;",
    "COPY app/ app/ — код застосунку копіюється після залежностей;",
    "RUN useradd + USER appuser — сервіс працює не від root;",
    "EXPOSE 8000 — документує порт застосунку;",
    "HEALTHCHECK — Docker періодично опитує /health і позначає контейнер healthy/unhealthy;",
    "CMD gunicorn — запуск виробничим WSGI-сервером у форматі exec (2 робочі процеси).",
])
file_listing(d, f"{R}/.dockerignore", ".dockerignore")
para(d, ".dockerignore виключає з контексту збірки віртуальне середовище, кеш Python і файли SQLite.")

h1(d, "5. Лістинг Docker Compose та опис використаних можливостей")
file_listing(d, f"{R}/docker-compose.yml", "docker-compose.yml")
bullets(d, [
    "services — три сервіси: db, api, pgadmin;",
    "image / build — db і pgadmin беруться з готових образів, api збирається з локального Dockerfile;",
    "environment з підстановкою ${VAR:-default} — параметри БД і паролі можна перевизначити змінними середовища чи файлом .env, значення за замовчуванням навчальні;",
    "volumes — іменовані volume pgdata та pgadmin-data для постійного зберігання даних БД і налаштувань pgAdmin;",
    "networks: backend — спільна мережа, у якій сервіси звертаються один до одного за іменем (api підключається до хоста db:5432);",
    "healthcheck (pg_isready) і depends_on з condition: service_healthy — api стартує лише тоді, коли БД справді готова приймати з’єднання;",
    "ports — публікація портів: 8000 (API), 5050 (pgAdmin), 127.0.0.1:5433 → 5432 (БД лише для хоста).",
])

h1(d, "6. Лістинг build-скриптів та коду застосунку")
file_listing(d, f"{R}/deploy.sh", "deploy.sh (bash-скрипт розгортання)")
file_listing(d, f"{R}/requirements.txt", "requirements.txt (залежності Python)")
file_listing(d, f"{R}/app/main.py", "app/main.py (код застосунку)")

h1(d, "Висновки")
para(d, "У ході роботи створено власний REST-застосунок, упаковано його в Docker-образ, налагоджено мультиконтейнерне "
        "середовище з PostgreSQL і pgAdmin за допомогою Docker Compose, організовано зберігання даних у volume та "
        "автоматизовано розгортання bash-скриптом. Перевірено, що дані переживають видалення контейнерів, а застосунок "
        "на хості може працювати з БД у контейнері. Код і скрипти розміщено в репозиторії на GitHub (посилання додається "
        "коментарем до роботи на DL).")
d.save(OUT)
print("saved", OUT)
