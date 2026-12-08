import base64
import io
import json
from pathlib import Path
import requests

from app import config
from app.db import DB
from app.repositories import ClinicRepository, DoctorRepository
from app.services.decision_service import saw_compare


MEDICAL_RULES = """Сен Qamqor AI ақпараттық медициналық көмекшісісің. Қазақ тілінде қарапайым әрі түсінікті жауап бер.
Диагноз қойма, дәрі немесе ем тағайындама. Зертхананың референстік мәнін, өлшем бірлігін және
контекстті ескер. Мәлімет жетпесе, оны ашық айт. Қауіпті симптомдар сипатталса, жедел көмекке
жүгінуді ұсын. Нәтиже дәрігердің бағасын алмастырмайтынын әрдайым ескерт.
Тек берілген ақпаратқа сүйен, ойдан көрсеткіш қоспа. Нақты дәрігер не клиника туралы сұралса,
деректі тек қолжетімді құралдардан ал; дерекқор қосылмаса, оны ашық айт. Клиника рейтингісін
медициналық сапаның дәлелі ретінде көрсетпе.
"""


AGENT_TOOLS = [
    {
        "type": "function",
        "name": "search_clinics",
        "description": "PostgreSQL дерекқорынан атауы немесе мекенжайы бойынша клиника іздеу.",
        "parameters": {
            "type": "object",
            "properties": {"search_text": {"type": "string", "description": "Клиника атауы, қала не мекенжай бөлігі."}},
            "required": ["search_text"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "search_doctors",
        "description": "PostgreSQL дерекқорынан мамандық және қала бойынша дәрігер іздеу.",
        "parameters": {
            "type": "object",
            "properties": {
                "specialization": {"type": "string", "description": "Мамандық атауы немесе бос жол."},
                "city": {"type": "string", "description": "Қала атауы немесе бос жол."},
            },
            "required": ["specialization", "city"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "compare_clinics_saw",
        "description": "Пайдаланушы берген клиника көрсеткіштерін SAW әдісімен салыстыру. Қашықтық пен баға минимум, рейтинг пен қолжетімділік максимум критерийлері.",
        "parameters": {
            "type": "object",
            "properties": {
                "clinics": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "distance": {"type": "number"},
                            "price": {"type": "number"},
                            "rating": {"type": "number"},
                            "access": {"type": "number"},
                        },
                        "required": ["name", "distance", "price", "rating", "access"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["clinics"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]


class AIService:
    def __init__(self):
        self.provider = config.AI_PROVIDER
        self.api_key = config.OPENAI_API_KEY
        self.model = config.OLLAMA_MODEL if self.provider == "ollama" else config.OPENAI_MODEL
        self.client = None
        self.client_error = ""
        if self.provider == "ollama":
            # The OpenAI key is not used by Ollama; the model runs on this computer.
            self.client = "ollama"
        elif self.provider == "openai" and self.api_key:
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            except ImportError:
                self.client_error = "OpenAI кітапханасы жоқ. requirements.txt бойынша тәуелділіктерді орнатыңыз."
        elif self.provider == "openai":
            self.client_error = "OpenAI үшін API кілті керек. Тегін жергілікті режимге AI_PROVIDER=ollama орнатыңыз."
        else:
            self.client_error = "AI_PROVIDER мәні ollama немесе openai болуы керек."
        self.clinics = ClinicRepository()
        self.doctors = DoctorRepository()

    def _check_client(self):
        if not self.client:
            raise RuntimeError(self.client_error or "AI көмекшісі уақытша қолжетімсіз.")

    def ask(self, question, context="", history=None):
        self._check_client()
        if self.provider == "ollama":
            messages = [{"role": "system", "content": MEDICAL_RULES}]
            messages.extend(
                {"role": item.get("role", "user"), "content": item.get("text", "")}
                for item in (history or [])[-8:]
                if item.get("role") in ("user", "assistant")
            )
            user_message = question.strip()
            if context:
                user_message += "\n\nРұқсат берілген медициналық контекст:\n" + context[:9000]
            messages.append({"role": "user", "content": user_message})
            return self._ask_ollama(messages, use_tools=True)

        input_items = [
            {"role": item.get("role", "user"), "content": item.get("text", "")}
            for item in (history or [])[-8:]
            if item.get("role") in ("user", "assistant")
        ]
        user_message = question.strip()
        if context:
            user_message += "\n\nРұқсат берілген медициналық контекст:\n" + context[:9000]
        input_items.append({"role": "user", "content": user_message})

        response = self.client.responses.create(
            model=self.model,
            instructions=MEDICAL_RULES,
            input=input_items,
            tools=AGENT_TOOLS,
            tool_choice="auto",
            max_output_tokens=1200,
        )

        # Responses function tools are executed locally, then their results are
        # returned to the model. Limit the loop so a malformed response cannot
        # trigger unbounded API calls.
        for _ in range(4):
            calls = [item for item in response.output if item.type == "function_call"]
            if not calls:
                answer = (response.output_text or "").strip()
                if not answer:
                    raise RuntimeError("AI бос жауап қайтарды. Сұрағыңызды басқаша қойып көріңіз.")
                return answer

            outputs = []
            for call in calls:
                try:
                    arguments = json.loads(call.arguments)
                    result = self._run_tool(call.name, arguments)
                except (ValueError, TypeError, KeyError) as error:
                    result = {"error": f"Құрал параметрлері жарамсыз: {error}"}
                outputs.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(result, ensure_ascii=False),
                })

            response = self.client.responses.create(
                model=self.model,
                instructions=MEDICAL_RULES,
                previous_response_id=response.id,
                input=outputs,
                tools=AGENT_TOOLS,
                tool_choice="auto",
                max_output_tokens=1200,
            )

        raise RuntimeError("AI агенті тым көп құрал шақырды. Сұрағыңызды нақтылап қайта жіберіңіз.")

    def _ollama_tool_specs(self):
        specs = []
        for item in AGENT_TOOLS:
            function = {key: value for key, value in item.items() if key not in ("type", "strict")}
            specs.append({"type": "function", "function": function})
        return specs

    def _ollama_chat(self, messages, use_tools=False):
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.2},
        }
        if use_tools:
            payload["tools"] = self._ollama_tool_specs()
        try:
            response = requests.post(
                f"{config.OLLAMA_BASE_URL}/api/chat", json=payload, timeout=(5, 300)
            )
        except requests.exceptions.ConnectionError as error:
            raise RuntimeError(
                "Жергілікті AI қосылмаған. Ollama-ны орнатып, `ollama pull "
                f"{self.model}` орындаңыз, содан кейін қосымшаны қайта іске қосыңыз."
            ) from error
        except requests.exceptions.Timeout as error:
            raise RuntimeError("Жергілікті AI ұзақ жауап беріп жатыр. Біраздан соң қайта көріңіз.") from error

        if response.status_code == 404:
            raise RuntimeError(
                f"{self.model} моделі жүктелмеген. Терминалда `ollama pull {self.model}` орындаңыз."
            )
        if not response.ok:
            raise RuntimeError(f"Ollama қатесі ({response.status_code}): {response.text[:500]}")
        try:
            return response.json().get("message", {})
        except ValueError as error:
            raise RuntimeError("Ollama түсініксіз жауап қайтарды.") from error

    def _ask_ollama(self, messages, use_tools=False):
        for _ in range(4):
            message = self._ollama_chat(messages, use_tools=use_tools)
            calls = message.get("tool_calls") or []
            if not calls:
                answer = (message.get("content") or "").strip()
                if not answer:
                    raise RuntimeError("AI бос жауап қайтарды. Сұрағыңызды басқаша қойып көріңіз.")
                return answer

            messages.append(message)
            for call in calls:
                function = call.get("function") or {}
                name = function.get("name", "")
                arguments = function.get("arguments", {})
                try:
                    if isinstance(arguments, str):
                        arguments = json.loads(arguments)
                    result = self._run_tool(name, arguments)
                except (ValueError, TypeError, KeyError) as error:
                    result = {"error": f"Құрал параметрлері жарамсыз: {error}"}
                messages.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": json.dumps(result, ensure_ascii=False),
                })

        raise RuntimeError("AI агенті тым көп құрал шақырды. Сұрағыңызды нақтылап қайта жіберіңіз.")

    def _run_tool(self, name, arguments):
        if name == "search_clinics":
            if not DB.is_ready():
                return {"error": "Клиникаларды іздеу үшін PostgreSQL дерекқоры қосылуы керек."}
            query = str(arguments.get("search_text", "")).strip()[:100]
            rows = self.clinics.list_clinics(query)[:8]
            return {"clinics": [
                {"name": row.get("name"), "city": row.get("city"), "address": row.get("address")}
                for row in rows
            ]}

        if name == "search_doctors":
            if not DB.is_ready():
                return {"error": "Дәрігерлерді іздеу үшін PostgreSQL дерекқоры қосылуы керек."}
            specialty = str(arguments.get("specialization", "")).strip()[:100]
            city = str(arguments.get("city", "")).strip()[:80]
            rows = self.doctors.list_doctors(specialty, city)[:8]
            return {"doctors": [
                {
                    "name": row.get("full_name"),
                    "specialization": row.get("specialization"),
                    "experience_years": row.get("experience_years"),
                    "clinic": row.get("clinic_name"),
                    "city": row.get("city"),
                    "address": row.get("address"),
                }
                for row in rows
            ]}

        if name == "compare_clinics_saw":
            clinics = arguments.get("clinics", [])
            if not isinstance(clinics, list) or len(clinics) > 20:
                return {"error": "Салыстыруға 20-ға дейін клиника жіберуге болады."}
            if any(float(row.get("access", 0)) not in (0.0, 1.0) for row in clinics):
                return {"error": "Қолжетімділік мәні 0 немесе 1 болуы керек."}
            weights = {"distance": 0.30, "price": 0.25, "rating": 0.30, "access": 0.15}
            directions = {"distance": "min", "price": "min", "rating": "max", "access": "max"}
            return {"ranking": saw_compare(clinics, weights, directions)}

        return {"error": "Бұл құрал анықталмады."}

    def explain_document(self, extracted_text):
        self._check_client()
        question = (
            "Медициналық құжаттағы көрсеткіштерді пациентке түсінікті тілмен түсіндір. "
            "Көрсеткіш атауын, мәнін, өлшем бірлігін және құжатта болса референстік аралығын көрсет. "
            "Қандай мәлімет жетіспейтінін жаз. Диагноз немесе ем тағайындама."
        )
        return self.ask(question, extracted_text)

    def explain_file(self, file_path, extracted_text=""):
        """Read a PNG/JPG or scanned PDF with the model after user consent."""
        self._check_client()
        path = Path(file_path)
        if extracted_text.strip():
            return self.explain_document(extracted_text)

        prompt = (
            f"{MEDICAL_RULES}\n"
            "Бұл медициналық құжаттың суреті. Ондағы көрінетін көрсеткіштерді ғана оқы. "
            "Нәтижені: 1) табылған көрсеткіштер кестесі, 2) құжаттағы референстік аралық, "
            "3) түсінікті қысқаша түсіндірме, 4) дәрігерге қоятын сұрақтар ретінде бер. "
            "Оқылмайтын деректерді ойдан толтырма, 'оқылмады' деп жаз. Диагноз қойма және ем тағайындама."
        )
        if self.provider == "ollama":
            images = []
            if path.suffix.lower() == ".pdf":
                try:
                    import fitz
                except ImportError as error:
                    raise RuntimeError("PDF суретін AI-ға көрсету үшін PyMuPDF тәуелділігін орнатыңыз.") from error
                with fitz.open(path) as pdf:
                    if len(pdf) == 0:
                        raise ValueError("PDF файлы бос.")
                    for page in list(pdf)[:4]:
                        pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                        images.append(base64.b64encode(pix.tobytes("png")).decode("ascii"))
            else:
                try:
                    from PIL import Image, ImageOps
                except ImportError as error:
                    raise RuntimeError("Суретті AI-ға көрсету үшін Pillow тәуелділігін орнатыңыз.") from error
                with Image.open(path) as source:
                    image = ImageOps.exif_transpose(source).convert("RGB")
                    image.thumbnail((2200, 2200))
                    buffer = io.BytesIO()
                    image.save(buffer, format="PNG", optimize=True)
                images.append(base64.b64encode(buffer.getvalue()).decode("ascii"))
            message = {"role": "user", "content": prompt, "images": images}
            answer = self._ollama_chat([{"role": "system", "content": MEDICAL_RULES}, message])
            return (answer.get("content") or "").strip()

        content = [{"type": "input_text", "text": prompt}]
        if path.suffix.lower() == ".pdf":
            import fitz

            with fitz.open(path) as pdf:
                if len(pdf) == 0:
                    raise ValueError("PDF файлы бос.")
                for page in list(pdf)[:4]:
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                    image_data = base64.b64encode(pix.tobytes("png")).decode("ascii")
                    content.append({"type": "input_image", "image_url": f"data:image/png;base64,{image_data}"})
        else:
            # Convert supported image formats to PNG before sending them to the vision model.
            from PIL import Image, ImageOps

            with Image.open(path) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
                image.thumbnail((2200, 2200))
                buffer = io.BytesIO()
                image.save(buffer, format="PNG", optimize=True)
            image_data = base64.b64encode(buffer.getvalue()).decode("ascii")
            content.append({"type": "input_image", "image_url": f"data:image/png;base64,{image_data}"})

        response = self.client.responses.create(
            model=self.model,
            input=[{"role": "user", "content": content}],
        )
        return response.output_text.strip()
