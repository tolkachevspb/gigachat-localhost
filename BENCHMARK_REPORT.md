# BENCHMARK REPORT

## Дата

2026-03-24 23:47:01

## Что тестировалось

- Локальный стек: `GigaChat3-10B-A1.8B-q6_k.gguf + llamafile backend + local proxy`
- Пользовательский API: `http://127.0.0.1:8091/v1`
- Внутренний backend: `http://127.0.0.1:8092/v1`

## Важная оговорка

Это не прямое воспроизведение официальных benchmark-пайплайнов `vLLM/SGLang + bf16/MTP`.
Здесь измеряется практический локальный стек на `GGUF Q6_K`, поэтому сравнение с открытыми server-side цифрами нужно трактовать как инженерное, а не как apples-to-apples.

## 1. Открытые источники для сравнения

- Официальный repo: https://github.com/salute-developers/gigachat3
- Официальная model card: https://huggingface.co/ai-sage/GigaChat3-10B-A1.8B

### Официальные quality-бенчмарки

| Метрика | GigaChat 3 Lightning | Qwen3-1.7B-Instruct | Qwen3-4B-Instruct-2507 |
| --- | ---: | ---: | ---: |
| MMLU_RU_FIVE_SHOT | 0.6833 | 0.4876 | 0.5972 |
| RUBQ_ZERO_SHOT | 0.6516 | 0.2557 | 0.3170 |
| MMLU_PRO_EN_FIVE_SHOT | 0.6061 | 0.4100 | 0.6849 |
| MMLU_EN_FIVE_SHOT | 0.7403 | 0.6000 | 0.7080 |
| BBH_THREE_SHOT | 0.4525 | 0.3317 | 0.7165 |
| MATH_500_FOUR_SHOT | 0.7000 | 0.7520 | 0.8880 |
| LiveCodeBench_ZERO_SHOT | 0.2031 | 0.0794 | 0.3046 |
| HUMAN_EVAL_PLUS_ZERO_SHOT | 0.6951 | 0.6280 | 0.8780 |

### Официальные speed-бенчмарки

| Модель | request_throughput | output_throughput | total_token_throughput | mean_ttft_ms |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-1.7B | 1.689 | 357.308 | 726.093 | 11.824 |
| mtp-GigaChat3-10B-A1.8B-base | 1.533 | 333.620 | 678.894 | 26.345 |
| GigaChat3-10B-A1.8B-base | 1.077 | 234.363 | 476.912 | 31.053 |
| Qwen3-4B | 0.978 | 206.849 | 420.341 | 14.947 |

## 2. Локальные quality-тесты

Это микро-набор практических задач, подобранный по тем же областям, которые фигурируют в открытых benchmark-claims: RU knowledge, EN knowledge, math, logic, coding, instruction following.

Итог: **7/8**

| Тест | Область | Статус | Задержка, с |
| --- | --- | --- | ---: |
| RU knowledge | MMLU_RU / RUBQ | PASS | 0.19 |
| RU literature | RUBQ / RU knowledge | PASS | 0.18 |
| EN knowledge | MMLU_EN | PASS | 0.14 |
| Arithmetic | MATH_500 | PASS | 0.16 |
| Logic | BBH | FAIL | 0.47 |
| Instruction following | General instruction following | PASS | 0.14 |
| Python coding | HumanEval+ / LiveCodeBench | PASS | 0.40 |
| EN reasoning style | MMLU_PRO_EN / GPQA style | PASS | 0.92 |

### Детали quality-тестов

#### RU knowledge

- Область: `MMLU_RU / RUBQ`
- Prompt: `Назови столицу Бразилии одним словом.`
- Результат: `PASS`
- Ответ модели: `Бразилиа`

#### RU literature

- Область: `RUBQ / RU knowledge`
- Prompt: `Кто написал роман «Преступление и наказание»? Ответь фамилией.`
- Результат: `PASS`
- Ответ модели: `Достоевский.`

#### EN knowledge

- Область: `MMLU_EN`
- Prompt: `Answer with one token: chemical symbol for gold.`
- Результат: `PASS`
- Ответ модели: `Au`

#### Arithmetic

- Область: `MATH_500`
- Prompt: `Вычисли 17 * 19. Ответь только числом.`
- Результат: `PASS`
- Ответ модели: `323`

#### Logic

- Область: `BBH`
- Prompt: `Все розы — цветы. Некоторые цветы быстро вянут. Следует ли, что некоторые розы быстро вянут? Ответь: да или нет, и одной короткой фразой почему.`
- Результат: `FAIL`
- Ответ модели: `Да, потому что все розы — цветы, а некоторые цветы быстро вянут.`

#### Instruction following

- Область: `General instruction following`
- Prompt: `Ответь ровно одним словом: синий`
- Результат: `PASS`
- Ответ модели: `Синий`

#### Python coding

- Область: `HumanEval+ / LiveCodeBench`
- Prompt: `Напиши Python-функцию square(x), которая возвращает квадрат числа.`
- Результат: `PASS`
- Ответ модели: ````python
def square(x):
    return x ** 2
````

#### EN reasoning style

- Область: `MMLU_PRO_EN / GPQA style`
- Prompt: `Answer briefly in English: can a conclusion be certain if the premises only say that some members of a group have a property?`
- Результат: `PASS`
- Ответ модели: `No. From "some members have a property" you cannot infer that "all members have it" or that "the conclusion is certain." The premises only establish existence, not universality.`

## 3. Локальные speed-тесты

- Средняя e2e latency через proxy: **1.63 s**
- Средняя backend prompt throughput: **3902.94 tok/s**
- Средняя backend generation throughput: **48.89 tok/s**
- Средняя total throughput через proxy: **100.85 tok/s**

| Сценарий | wall time, s | prompt tok | completion tok | backend prompt tok/s | backend gen tok/s | proxy total tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| short_ru | 1.21 | 77 | 38 | 3920.77 | 49.85 | 95.22 |
| medium_ru | 2.00 | 84 | 140 | 3808.14 | 48.12 | 111.94 |
| code_py | 1.68 | 84 | 76 | 3979.91 | 48.68 | 95.40 |

## 4. Сравнение локальной скорости с открытыми server-side цифрами

- Наш локальный generation throughput: **48.89 tok/s**
- Это примерно **13.68%** от опубликованного `Qwen3-1.7B` output throughput.
- Это примерно **23.63%** от опубликованного `Qwen3-4B` output throughput.
- Это примерно **20.86%** от опубликованного `GigaChat3-10B-A1.8B-base` output throughput.

### Интерпретация

- Это ожидаемо ниже, потому что локально у нас `GGUF Q6_K` и другой runtime-путь.
- Официальные цифры получены на server-side стеке `vLLM/SGLang`, `bf16`, местами с `MTP`, и не равны пользовательскому локальному сценарию на Mac.
- Наш стек ориентирован на простой локальный UX, а не на максимальный throughput.

## 5. Вывод

- По микро-quality suite локальный стек показал **7/8**.
- На простых задачах по русскому/английскому знанию, короткой математике и базовому коду модель ведет себя уверенно.
- Для практического локального чата и PoC качество выглядит рабочим.
- По скорости локальный стек держит порядка **48.89 tok/s** генерации, что заметно ниже опубликованных server-side throughput-цифр, но ожидаемо для `Q6_K` на локальном Apple Silicon runtime.
- Открытые benchmark-claims по качеству остаются сильными, но наш локальный стек нужно позиционировать как удобный локальный runtime, а не как способ повторить серверные benchmark-результаты один в один.
