import mimetypes
import re
import shutil
import uuid
from pathlib import Path

from app import config
from app.repositories import DocumentRepository, LabRepository, PatientRepository


class DocumentService:
    def __init__(self):
        self.documents = DocumentRepository()
        self.labs = LabRepository()
        self.patients = PatientRepository()

    def read_file(self, file_path):
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError("Таңдалған файл табылмады.")
        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("Файл көлемі 10 МБ-тан аспауы керек.")

        ext = path.suffix.lower()
        if ext == ".pdf":
            text = self._read_pdf(path)
        elif ext in (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"):
            text = self._read_image(path)
        else:
            raise ValueError("Тек PDF, PNG, JPG, JPEG, BMP және TIFF файлдарын жүктеуге болады.")

        new_name = f"{uuid.uuid4().hex[:10]}_{path.name}"
        target = config.DOCUMENT_DIR / new_name
        shutil.copy2(path, target)
        return {
            "text": text.strip(),
            "path": str(target),
            "name": path.name,
            "mime": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
            "extension": ext,
        }

    def _read_pdf(self, path):
        try:
            import fitz
        except ImportError as error:
            raise RuntimeError("PDF құжаттарын оқу үшін PyMuPDF тәуелділігін орнатыңыз.") from error

        with fitz.open(path) as pdf:
            text = "\n".join(page.get_text("text") for page in pdf).strip()
            if text:
                return text
            # Сканерленген PDF болса, OCR бар кезде оқимыз. OCR жоқ болса, AI көру модулі оқи алады.
            if not config.TESSERACT_CMD:
                return ""
            try:
                from PIL import Image
            except ImportError as error:
                raise RuntimeError("Сканерленген PDF құжаттарын оқу үшін Pillow тәуелділігін орнатыңыз.") from error
            parts = []
            for page in pdf:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                try:
                    parts.append(self._ocr(image))
                except Exception:
                    return ""
            return "\n".join(parts)

    def _read_image(self, path):
        try:
            from PIL import Image
        except ImportError as error:
            raise RuntimeError("Сурет құжаттарын оқу үшін Pillow тәуелділігін орнатыңыз.") from error

        image = Image.open(path)
        try:
            return self._ocr(image)
        except Exception:
            # OCR болмаса, сурет файл ретінде сақталады және AI Vision арқылы талданады.
            return ""

    def _ocr(self, image):
        try:
            import pytesseract
        except ImportError as error:
            raise RuntimeError("OCR қолдану үшін pytesseract тәуелділігін орнатыңыз.") from error

        if config.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
        return pytesseract.image_to_string(image, lang=config.OCR_LANG)

    def extract_common_values(self, text):
        patterns = [
            ("Гемоглобин", r"гемоглобин|hemoglobin|hgb", "г/л"),
            ("Глюкоза", r"глюкоза|glucose", "ммоль/л"),
            ("Холестерин", r"холестерин|cholesterol", "ммоль/л"),
            ("Лейкоциттер", r"лейкоцит[а-я]*|wbc", "10⁹/л"),
            ("Тромбоциттер", r"тромбоцит[а-я]*|platelets|plt", "10⁹/л"),
        ]
        results = []
        for title, pattern, unit in patterns:
            for line in text.splitlines():
                if re.search(pattern, line, re.IGNORECASE):
                    numbers = re.findall(r"(?<!\d)(\d+[.,]?\d*)", line)
                    if numbers:
                        results.append((title, numbers[-1].replace(",", "."), unit))
                        break
        return results

    def save_metadata(self, patient_id, result):
        if not patient_id:
            return None
        return self.documents.add_document(
            patient_id, result["name"], Path(result["name"]).suffix.lower().lstrip("."),
            result["path"], result["mime"], extracted_text=result.get("text", "")
        )

    def save_detected_labs(self, patient_id, values):
        if not patient_id:
            return
        for name, value, unit in values:
            self.labs.add_result(patient_id, name, value, unit)
