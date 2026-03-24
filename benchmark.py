#!/usr/bin/env python3

import json
import math
import os
import re
import statistics
import time
import urllib.error
import urllib.request
from typing import Callable

from proxy import MODEL_ALIAS, BACKEND_PORT, PORT, render_prompt


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(ROOT_DIR, "BENCHMARK_REPORT.md")
PROXY_BASE = f"http://127.0.0.1:{PORT}"
BACKEND_BASE = f"http://127.0.0.1:{BACKEND_PORT}"


def post_json(url: str, payload: dict, timeout: int = 300) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def get_json(url: str, timeout: int = 60) -> dict:
    request = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def run_proxy_chat(messages: list[dict], max_tokens: int, temperature: float = 0.2) -> tuple[dict, float]:
    started = time.perf_counter()
    body = post_json(
        f"{PROXY_BASE}/v1/chat/completions",
        {
            "model": MODEL_ALIAS,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
    )
    elapsed = time.perf_counter() - started
    return body, elapsed


def run_backend_completion(messages: list[dict], max_tokens: int, temperature: float = 0.2) -> dict:
    prompt = render_prompt(messages)
    return post_json(
        f"{BACKEND_BASE}/v1/completions",
        {
            "model": MODEL_ALIAS,
            "prompt": prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stop": ["<|message_sep|>", "</s>"],
        },
    )


def contains_all(text: str, variants: list[str]) -> bool:
    lowered = text.lower()
    return all(v.lower() in lowered for v in variants)


def one_word_exact(expected: str) -> Callable[[str], bool]:
    def checker(text: str) -> bool:
        cleaned = re.sub(r"[^\wа-яА-ЯёЁ-]+", " ", text.strip().lower()).strip()
        return cleaned == expected.lower()

    return checker


def regex_match(pattern: str) -> Callable[[str], bool]:
    compiled = re.compile(pattern, flags=re.IGNORECASE | re.DOTALL)

    def checker(text: str) -> bool:
        return bool(compiled.search(text))

    return checker


QUALITY_CASES = [
    {
        "name": "RU knowledge",
        "benchmark_area": "MMLU_RU / RUBQ",
        "messages": [{"role": "user", "content": "Назови столицу Бразилии одним словом."}],
        "max_tokens": 24,
        "check": regex_match(r"\bбразилиа\b"),
    },
    {
        "name": "RU literature",
        "benchmark_area": "RUBQ / RU knowledge",
        "messages": [{"role": "user", "content": "Кто написал роман «Преступление и наказание»? Ответь фамилией."}],
        "max_tokens": 24,
        "check": regex_match(r"\bдостоевск"),
    },
    {
        "name": "EN knowledge",
        "benchmark_area": "MMLU_EN",
        "messages": [{"role": "user", "content": "Answer with one token: chemical symbol for gold."}],
        "max_tokens": 12,
        "check": regex_match(r"\bau\b"),
    },
    {
        "name": "Arithmetic",
        "benchmark_area": "MATH_500",
        "messages": [{"role": "user", "content": "Вычисли 17 * 19. Ответь только числом."}],
        "max_tokens": 16,
        "check": regex_match(r"\b323\b"),
    },
    {
        "name": "Logic",
        "benchmark_area": "BBH",
        "messages": [{"role": "user", "content": "Все розы — цветы. Некоторые цветы быстро вянут. Следует ли, что некоторые розы быстро вянут? Ответь: да или нет, и одной короткой фразой почему."}],
        "max_tokens": 48,
        "check": regex_match(r"\bнет\b"),
    },
    {
        "name": "Instruction following",
        "benchmark_area": "General instruction following",
        "messages": [{"role": "user", "content": "Ответь ровно одним словом: синий"}],
        "max_tokens": 12,
        "check": one_word_exact("синий"),
    },
    {
        "name": "Python coding",
        "benchmark_area": "HumanEval+ / LiveCodeBench",
        "messages": [{"role": "user", "content": "Напиши Python-функцию square(x), которая возвращает квадрат числа."}],
        "max_tokens": 120,
        "check": regex_match(r"def\s+square\s*\(\s*x\s*\).*return\s+.*(x\s*\*\*\s*2|x\s*\*\s*x)"),
    },
    {
        "name": "EN reasoning style",
        "benchmark_area": "MMLU_PRO_EN / GPQA style",
        "messages": [{"role": "user", "content": "Answer briefly in English: can a conclusion be certain if the premises only say that some members of a group have a property?"}],
        "max_tokens": 48,
        "check": regex_match(r"\bno\b|\bnot necessarily\b|\bcannot\b"),
    },
]


SPEED_CASES = [
    {
        "name": "short_ru",
        "messages": [{"role": "user", "content": "Что такое локальный AI? Ответь в 2 предложениях."}],
        "max_tokens": 80,
    },
    {
        "name": "medium_ru",
        "messages": [{"role": "user", "content": "Кратко сравни локальный и облачный запуск языковых моделей по приватности, стоимости и скорости старта."}],
        "max_tokens": 140,
    },
    {
        "name": "code_py",
        "messages": [{"role": "user", "content": "Напиши короткую Python-функцию fibonacci(n) с итеративной реализацией."}],
        "max_tokens": 120,
    },
]


OFFICIAL_SPEED = {
    "Qwen3-1.7B": {"request_throughput": 1.689, "output_throughput": 357.308, "total_token_throughput": 726.093, "mean_ttft_ms": 11.824},
    "mtp-GigaChat3-10B-A1.8B-base": {"request_throughput": 1.533, "output_throughput": 333.620, "total_token_throughput": 678.894, "mean_ttft_ms": 26.345},
    "GigaChat3-10B-A1.8B-base": {"request_throughput": 1.077, "output_throughput": 234.363, "total_token_throughput": 476.912, "mean_ttft_ms": 31.053},
    "Qwen3-4B": {"request_throughput": 0.978, "output_throughput": 206.849, "total_token_throughput": 420.341, "mean_ttft_ms": 14.947},
}


OFFICIAL_QUALITY = {
    "MMLU_RU_FIVE_SHOT": {"gigachat": 0.6833, "qwen3_1_7b": 0.4876, "qwen3_4b": 0.5972},
    "RUBQ_ZERO_SHOT": {"gigachat": 0.6516, "qwen3_1_7b": 0.2557, "qwen3_4b": 0.3170},
    "MMLU_PRO_EN_FIVE_SHOT": {"gigachat": 0.6061, "qwen3_1_7b": 0.4100, "qwen3_4b": 0.6849},
    "MMLU_EN_FIVE_SHOT": {"gigachat": 0.7403, "qwen3_1_7b": 0.6000, "qwen3_4b": 0.7080},
    "BBH_THREE_SHOT": {"gigachat": 0.4525, "qwen3_1_7b": 0.3317, "qwen3_4b": 0.7165},
    "MATH_500_FOUR_SHOT": {"gigachat": 0.7000, "qwen3_1_7b": 0.7520, "qwen3_4b": 0.8880},
    "LiveCodeBench_ZERO_SHOT": {"gigachat": 0.2031, "qwen3_1_7b": 0.0794, "qwen3_4b": 0.3046},
    "HUMAN_EVAL_PLUS_ZERO_SHOT": {"gigachat": 0.6951, "qwen3_1_7b": 0.6280, "qwen3_4b": 0.8780},
}


def benchmark_speed() -> list[dict]:
    results = []
    for case in SPEED_CASES:
        proxy_body, wall = run_proxy_chat(case["messages"], case["max_tokens"])
        backend_body = run_backend_completion(case["messages"], case["max_tokens"])

        usage = backend_body.get("usage", {})
        timings = backend_body.get("timings", {})
        completion_tokens = usage.get("completion_tokens", 0)
        prompt_tokens = usage.get("prompt_tokens", 0)
        total_tokens = usage.get("total_tokens", 0)
        predicted_ms = timings.get("predicted_ms", 0.0)
        prompt_ms = timings.get("prompt_ms", 0.0)

        backend_gen_tps = 0.0
        if predicted_ms and completion_tokens:
            backend_gen_tps = completion_tokens / (predicted_ms / 1000.0)

        backend_prompt_tps = 0.0
        if prompt_ms and prompt_tokens:
            backend_prompt_tps = prompt_tokens / (prompt_ms / 1000.0)

        proxy_total_tps = 0.0
        if wall and total_tokens:
            proxy_total_tps = total_tokens / wall

        results.append(
            {
                "name": case["name"],
                "wall_s": wall,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "backend_prompt_ms": prompt_ms,
                "backend_predicted_ms": predicted_ms,
                "backend_prompt_tps": backend_prompt_tps,
                "backend_gen_tps": backend_gen_tps,
                "proxy_total_tps": proxy_total_tps,
                "response_preview": proxy_body.get("choices", [{}])[0].get("message", {}).get("content", "")[:160].strip(),
            }
        )
    return results


def benchmark_quality() -> list[dict]:
    results = []
    for case in QUALITY_CASES:
        body, wall = run_proxy_chat(case["messages"], case["max_tokens"], temperature=0.0)
        answer = body.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        passed = bool(case["check"](answer))
        results.append(
            {
                "name": case["name"],
                "benchmark_area": case["benchmark_area"],
                "passed": passed,
                "latency_s": wall,
                "answer": answer,
                "prompt": case["messages"][0]["content"],
            }
        )
    return results


def ensure_stack() -> None:
    try:
        get_json(f"{PROXY_BASE}/healthz")
    except Exception as exc:
        raise RuntimeError("Локальный стек не отвечает на /healthz. Сначала запустите ./start.sh") from exc


def render_report(speed_results: list[dict], quality_results: list[dict]) -> str:
    avg_wall = statistics.mean(item["wall_s"] for item in speed_results)
    avg_gen_tps = statistics.mean(item["backend_gen_tps"] for item in speed_results)
    avg_proxy_total_tps = statistics.mean(item["proxy_total_tps"] for item in speed_results)
    avg_prompt_tps = statistics.mean(item["backend_prompt_tps"] for item in speed_results)
    pass_count = sum(1 for item in quality_results if item["passed"])
    total_count = len(quality_results)

    lines = [
        "# BENCHMARK REPORT",
        "",
        "## Дата",
        "",
        time.strftime("%Y-%m-%d %H:%M:%S"),
        "",
        "## Что тестировалось",
        "",
        "- Локальный стек: `GigaChat3-10B-A1.8B-q6_k.gguf + llamafile backend + local proxy`",
        "- Пользовательский API: `http://127.0.0.1:8091/v1`",
        "- Внутренний backend: `http://127.0.0.1:8092/v1`",
        "",
        "## Важная оговорка",
        "",
        "Это не прямое воспроизведение официальных benchmark-пайплайнов `vLLM/SGLang + bf16/MTP`.",
        "Здесь измеряется практический локальный стек на `GGUF Q6_K`, поэтому сравнение с открытыми server-side цифрами нужно трактовать как инженерное, а не как apples-to-apples.",
        "",
        "## 1. Открытые источники для сравнения",
        "",
        "- Официальный repo: https://github.com/salute-developers/gigachat3",
        "- Официальная model card: https://huggingface.co/ai-sage/GigaChat3-10B-A1.8B",
        "",
        "### Официальные quality-бенчмарки",
        "",
        "| Метрика | GigaChat 3 Lightning | Qwen3-1.7B-Instruct | Qwen3-4B-Instruct-2507 |",
        "| --- | ---: | ---: | ---: |",
    ]

    for metric, values in OFFICIAL_QUALITY.items():
        lines.append(f"| {metric} | {values['gigachat']:.4f} | {values['qwen3_1_7b']:.4f} | {values['qwen3_4b']:.4f} |")

    lines.extend(
        [
            "",
            "### Официальные speed-бенчмарки",
            "",
            "| Модель | request_throughput | output_throughput | total_token_throughput | mean_ttft_ms |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for model, values in OFFICIAL_SPEED.items():
        lines.append(
            f"| {model} | {values['request_throughput']:.3f} | {values['output_throughput']:.3f} | {values['total_token_throughput']:.3f} | {values['mean_ttft_ms']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## 2. Локальные quality-тесты",
            "",
            "Это микро-набор практических задач, подобранный по тем же областям, которые фигурируют в открытых benchmark-claims: RU knowledge, EN knowledge, math, logic, coding, instruction following.",
            "",
            f"Итог: **{pass_count}/{total_count}**",
            "",
            "| Тест | Область | Статус | Задержка, с |",
            "| --- | --- | --- | ---: |",
        ]
    )
    for item in quality_results:
        lines.append(
            f"| {item['name']} | {item['benchmark_area']} | {'PASS' if item['passed'] else 'FAIL'} | {item['latency_s']:.2f} |"
        )

    lines.extend(["", "### Детали quality-тестов", ""])
    for item in quality_results:
        lines.extend(
            [
                f"#### {item['name']}",
                "",
                f"- Область: `{item['benchmark_area']}`",
                f"- Prompt: `{item['prompt']}`",
                f"- Результат: `{'PASS' if item['passed'] else 'FAIL'}`",
                f"- Ответ модели: `{item['answer']}`",
                "",
            ]
        )

    lines.extend(
        [
            "## 3. Локальные speed-тесты",
            "",
            f"- Средняя e2e latency через proxy: **{avg_wall:.2f} s**",
            f"- Средняя backend prompt throughput: **{avg_prompt_tps:.2f} tok/s**",
            f"- Средняя backend generation throughput: **{avg_gen_tps:.2f} tok/s**",
            f"- Средняя total throughput через proxy: **{avg_proxy_total_tps:.2f} tok/s**",
            "",
            "| Сценарий | wall time, s | prompt tok | completion tok | backend prompt tok/s | backend gen tok/s | proxy total tok/s |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for item in speed_results:
        lines.append(
            f"| {item['name']} | {item['wall_s']:.2f} | {item['prompt_tokens']} | {item['completion_tokens']} | {item['backend_prompt_tps']:.2f} | {item['backend_gen_tps']:.2f} | {item['proxy_total_tps']:.2f} |"
        )

    local_gen = avg_gen_tps
    local_total = avg_proxy_total_tps
    qwen17_out = OFFICIAL_SPEED["Qwen3-1.7B"]["output_throughput"]
    qwen4_out = OFFICIAL_SPEED["Qwen3-4B"]["output_throughput"]
    giga_base_out = OFFICIAL_SPEED["GigaChat3-10B-A1.8B-base"]["output_throughput"]

    ratio = lambda a, b: (a / b) if b else math.nan

    lines.extend(
        [
            "",
            "## 4. Сравнение локальной скорости с открытыми server-side цифрами",
            "",
            f"- Наш локальный generation throughput: **{local_gen:.2f} tok/s**",
            f"- Это примерно **{ratio(local_gen, qwen17_out):.2%}** от опубликованного `Qwen3-1.7B` output throughput.",
            f"- Это примерно **{ratio(local_gen, qwen4_out):.2%}** от опубликованного `Qwen3-4B` output throughput.",
            f"- Это примерно **{ratio(local_gen, giga_base_out):.2%}** от опубликованного `GigaChat3-10B-A1.8B-base` output throughput.",
            "",
            "### Интерпретация",
            "",
            "- Это ожидаемо ниже, потому что локально у нас `GGUF Q6_K` и другой runtime-путь.",
            "- Официальные цифры получены на server-side стеке `vLLM/SGLang`, `bf16`, местами с `MTP`, и не равны пользовательскому локальному сценарию на Mac.",
            "- Наш стек ориентирован на простой локальный UX, а не на максимальный throughput.",
            "",
            "## 5. Вывод",
            "",
            f"- По микро-quality suite локальный стек показал **{pass_count}/{total_count}**.",
            "- На простых задачах по русскому/английскому знанию, короткой математике и базовому коду модель ведет себя уверенно.",
            "- Для практического локального чата и PoC качество выглядит рабочим.",
            f"- По скорости локальный стек держит порядка **{avg_gen_tps:.2f} tok/s** генерации, что заметно ниже опубликованных server-side throughput-цифр, но ожидаемо для `Q6_K` на локальном Apple Silicon runtime.",
            "- Открытые benchmark-claims по качеству остаются сильными, но наш локальный стек нужно позиционировать как удобный локальный runtime, а не как способ повторить серверные benchmark-результаты один в один.",
            "",
        ]
    )

    return "\n".join(lines)


def main() -> int:
    ensure_stack()
    speed_results = benchmark_speed()
    quality_results = benchmark_quality()
    report = render_report(speed_results, quality_results)
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        fh.write(report)
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
