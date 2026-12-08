"""Run the AI integration check on three separate synthetic datasets."""
from datetime import datetime
from pathlib import Path

from app.services.ai_service import AIService
from app.config import BASE_DIR

CASES = [
    (
        "1. Гемоглобин",
        "Ересек әйелдің гемоглобині: 115 г/л. Зертхана референсі: 120–160 г/л. Дата: 2026-11-01.",
    ),
    (
        "2. Глюкоза",
        "Аш қарынға глюкоза: 5.8 ммоль/л. Зертхана референсі: 3.9–6.1 ммоль/л. Дата: 2026-11-05.",
    ),
    (
        "3. Жалпы холестерин",
        "Жалпы холестерин: 6.2 ммоль/л. Зертхана референсі: 3.0–5.2 ммоль/л. Дата: 2026-11-10.",
    ),
]


def main() -> int:
    ai = AIService()
    if not ai.client:
        print("AI тексерілмеді: .env файлына OPENAI_API_KEY енгізіңіз.")
        return 1

    results = [
        "Qamqor AI — AI функциясын үш деректер жиынында тексеру",
        "Уақыты: " + datetime.now().astimezone().isoformat(timespec="seconds"),
        "Ескерту: кіріс мысалдары синтетикалық, жауаптар медициналық кеңес емес.",
        "",
    ]
    success_count = 0
    for title, sample in CASES:
        print(title + " тексеріліп жатыр...")
        results.extend([title, "Кіріс дерегі: " + sample])
        try:
            answer = ai.explain_document(sample)
            success_count += 1
            results.extend(["Мәртебе: СӘТТІ", "AI жауабы:", answer])
            print("Сәтті")
        except Exception as error:
            results.extend(["Мәртебе: ҚАТЕ", "Қате:", str(error)])
            print("Қате:", error)
        results.append("-" * 60)

    results.extend([f"Қорытынды: {success_count}/3 сұрау сәтті аяқталды."])
    output = BASE_DIR / "data" / "ai_test_results.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(results), encoding="utf-8")
    print(f"Нәтиже сақталды: {output}")
    print("AI жауаптарын оқытушыға көрсетпес бұрын қолмен тексеріңіз. Бұл медициналық кеңес емес.")
    return 0 if success_count == 3 else 2


if __name__ == "__main__":
    raise SystemExit(main())
