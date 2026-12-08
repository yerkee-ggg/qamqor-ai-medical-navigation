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

## 3. Тегін жергілікті AI (API кілтінсіз)

Ollama-ны Windows жүйесіне [ресми сайттан](https://ollama.com/download/windows) орнатыңыз. Содан кейін PowerShell немесе терминалда:

```powershell
ollama pull qwen3-vl:2b
```

Модель шамамен 1.9 ГБ. Бірінші жүктегеннен кейін модель компьютерде жергілікті жұмыс істейді, API кілті мен ақылы API қажет емес. `.env.example` ішіндегі `AI_PROVIDER=ollama` әдепкі мәні жеткілікті. Ollama қосулы кезде Qamqor AI қосымшасын іске қосыңыз. Қосымша клиника/дәрігер іздеу, SAW салыстыру құралдарын пайдалана алады; құжат суреттерін түсіндіру үшін де осы модель қолданылады. Медициналық контекст тек пайдаланушы рұқсат бергеннен кейін жіберіледі.

## 4. Ақылы OpenAI-ды қосымша пайдалану

OpenAI қолданғыңыз келсе ғана `.env` ішінде `AI_PROVIDER=openai`, `OPENAI_API_KEY` және `OPENAI_MODEL` параметрлерін орнатыңыз. Бұл міндетті емес.

Жергілікті Ollama режимінде API кілті мен ақылы API қажет емес. OpenAI таңдасаңыз, API кілті бөлек қажет. Құжат немесе PostgreSQL медициналық контекстін AI-ға жіберу алдында қосымша пайдаланушы келісімін сұрайды.

## 5. 2GIS

2GIS Platform Manager арқылы тиісті сервистерді қосып, `.env` файлына кілттерді енгізіңіз:

```env
DGIS_CATALOG_KEY=...
DGIS_MAP_KEY=...
DGIS_ROUTING_KEY=...
```

Каталог іздеуі, интерактивті карта және сыртқы жаяу маршрут осы кілттердің рұқсаттарына тәуелді.

## 6. Email / OTP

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

## 7. OCR

Сканерленген құжаттарды жергілікті оқу үшін Tesseract OCR орнатып, `.env` файлын баптаңыз:

```env
TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe
OCR_LANG=rus+eng
```

## 8. AI тесттері

Бұл сценарий OpenAI провайдерін және жарамды API кілтін тексеруге арналған (Ollama-ға жүрмейді):

```powershell
.\.venv\Scripts\python.exe tests\run_ai_checks.py
```

Нәтиже `data/ai_test_results.txt` файлына сақталады. Нақты пациенттердің жеке деректерін тестке енгізбеңіз.

## 9. Қосымшаны іске қосу және тесттер

```powershell
.\.venv\Scripts\python.exe tools\check_postgres.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\run_windows.bat
```

Құпиясөздер мен API кілттері архивке кірмейді. `.env` файлын ешкімге жібермеңіз және жария репозиторийге жүктемеңіз.
