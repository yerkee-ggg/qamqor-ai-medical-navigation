# Qamqor AI — орнату және API кілттерін баптау

## 1. Python ортасын дайындау

Windows жүйесінде `setup_windows.bat` файлын іске қосыңыз немесе PowerShell-де:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

PowerShell ортасын қолмен белсендіру міндетті емес.

## 2. Дайын PostgreSQL базасына қосылу

`qamqor_ai` базасы және оның 20 кестесі бұрыннан жасалған болса, `CREATE DATABASE` және толық SQL орнату скрипттерін қайта орындамаңыз.

`.env` файлына жергілікті PostgreSQL параметрлерін жазыңыз:

```env
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=qamqor_ai
DB_USER=postgres
DB_PASSWORD=сіздің_postgres_пароліңіз
```

Қосылым мен кестелерді тексеріңіз:

```powershell
.\.venv\Scripts\python.exe tools\check_postgres.py
```

Егер база мүлде жаңадан жасалса ғана:
1. `database/00_CREATE_DATABASE.sql` скриптін `postgres` базасында бір рет орындаңыз.
2. Жаңа `qamqor_ai` базасына қосылыңыз.
3. `database/schema.sql` немесе толық `database/01_FULL_SETUP.sql` сценарийін орындаңыз.

Тек клиника/дәрігер демо жазбалары қажет болса, `database/demo_data.sql` скриптін `qamqor_ai` ішінде бір рет орындаңыз. Барлық демодеректер ойдан шығарылған.

## 3. OpenAI AI

`.env` ішінде:

```env
OPENAI_API_KEY=сіздің_api_кілт
OPENAI_MODEL=gpt-6-luna
```

AI чат пен құжатты түсіндіру функциялары үшін OpenAI API кілті және API есепшоты қажет болуы мүмкін. ChatGPT жазылымы API қолжетімділігін автоматты түрде бермейді. Құжат немесе PostgreSQL медициналық контекстін AI-ға жіберу алдында қосымша пайдаланушы келісімін сұрайды.

## 4. 2GIS

2GIS Platform Manager арқылы тиісті сервистерді қосып, `.env` файлына кілттерді енгізіңіз:

```env
DGIS_CATALOG_KEY=...
DGIS_MAP_KEY=...
DGIS_ROUTING_KEY=...
```

Каталог іздеуі, интерактивті карта және сыртқы жаяу маршрут осы кілттердің рұқсаттарына тәуелді.

## 5. Email / OTP

Gmail үшін App Password пайдалану ұсынылады:

```env
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=google_app_password
EMAIL_FROM=your_email@gmail.com
EMAIL_USE_TLS=true
APP_DEBUG=false
```

SMTP бапталмаған кезде тек локалды әзірлеу режимінде `APP_DEBUG=true` болса, OTP экранда көрсетілуі мүмкін.

## 6. OCR

Сканерленген құжаттарды жергілікті оқу үшін Tesseract OCR орнатып, `.env` файлын баптаңыз:

```env
TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe
OCR_LANG=rus+eng
```

## 7. AI тесттері

Үш синтетикалық медициналық мысалды нақты API кілтімен тексеру:

```powershell
.\.venv\Scripts\python.exe tests\run_ai_checks.py
```

Нәтиже `data/ai_test_results.txt` файлына сақталады. Нақты пациенттердің жеке деректерін тестке енгізбеңіз.

## 8. Қосымшаны іске қосу және тесттер

```powershell
.\.venv\Scripts\python.exe tools\check_postgres.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\run_windows.bat
```

Құпиясөздер мен API кілттері архивке кірмейді. `.env` файлын ешкімге жібермеңіз және жария репозиторийге жүктемеңіз.
