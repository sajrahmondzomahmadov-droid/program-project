import os
import json
import urllib.request
import urllib.error


def _local_plan(tasks):
    """Пошаговый план без ИИ, если LLM_API_KEY не задан."""
    if not tasks:
        return "Введите задачу в поле — и я предложу пошаговый план."
    task = tasks[0]
    title = task.get("title") or "Задача"
    desc = (task.get("description") or "").strip()
    out = [f"Задача: «{title}»"]
    if desc:
        out.append(f"Описание: {desc}")
    out += [
        "",
        "Пошаговый план:",
        "1. Сформулируйте конечный результат одним предложением.",
        "2. Разбейте задачу на 3–5 небольших шагов.",
        "3. Выберите первый шаг, который можно сделать за 15 минут.",
        "4. Сделайте его и отметьте прогресс.",
        "5. Проверьте результат и скорректируйте план.",
    ]
    return "\n".join(out)


def analyze_tasks(tasks):
    """Анализирует задачи и даёт практические рекомендации (LLM или локально)."""
    api_key = os.getenv("LLM_API_KEY")
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1/chat/completions")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")

    if not tasks:
        return "Введите задачу в поле — и я предложу пошаговый план."

    if not api_key:
        return _local_plan(tasks)

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Ты помощник по выполнению задач. Для задачи дай краткий "
                    "пошаговый план на русском: 3–6 конкретных шагов, "
                    "первый шаг — самый маленький и выполнимый за 15 минут."
                ),
            },
            {
                "role": "user",
                "content": "Помоги выполнить задачу:\n" + json.dumps(tasks, ensure_ascii=False),
            },
        ],
        "temperature": 0.3,
    }
    req = urllib.request.Request(
        base_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"]
    except (urllib.error.URLError, KeyError, ValueError, TimeoutError):
        return _local_plan(tasks)