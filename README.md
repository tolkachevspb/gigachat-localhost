# GigaChat localhost for macOS Apple Silicon

Практичный локальный проект для запуска `GigaChat 3 Lightning` / `GigaChat3-10B-A1.8B` на macOS Apple Silicon с упором на простой UX и target-профиль `<= 16 GB RAM`.

Локальный open-source стек вокруг официального `GigaChat 3 Lightning`, собранный для сценария:

- `git clone`
- `./bootstrap.sh bootstrap`
- `./llm.sh start`
- открыть браузер и работать локально

Проект опирается на официальный upstream:

- `https://github.com/salute-developers/gigachat3`
- `https://huggingface.co/ai-sage/GigaChat3-10B-A1.8B-GGUF`

## Why This Repo Exists

Официальные исходники и GGUF уже позволяют локальный запуск модели, но для практического ежедневного использования обычно не хватает:

- простого bootstrap-сценария
- понятных shell helper-команд
- базового smoke test
- русскоязычной документации под macOS Apple Silicon
- честного baseline-профиля под ограничение памяти

Этот репозиторий решает именно эту задачу.

## At A Glance

| Параметр | Значение |
| --- | --- |
| Модель | `GigaChat3-10B-A1.8B` |
| Квант по умолчанию | `Q6_K` |
| Runtime | `llamafile v0.10.0` |
| Платформа | `macOS Apple Silicon` |
| UI | встроенный web UI `llamafile` |
| API | OpenAI-compatible `/v1` |
| Целевой профиль | практичный локальный режим около `16 GB RAM` |

## Текущий статус

Техническая разведка уже дала рабочий результат.

Что подтверждено на практике:

- официальный `GGUF` реально стартует локально
- `llamafile v0.10.0` умеет загрузить модель на Apple Silicon через Metal
- OpenAI-compatible API отвечает
- `chat.completions` работает
- для стабильного старта нужен обход встроенного `chat_template` из GGUF:
  - `--no-jinja --chat-template gigachat`
- сырой `llamafile` chat-serving для этой модели течет служебными токенами
- рабочий пользовательский режим обеспечивается через local proxy поверх `/v1/completions`

## Текущая рабочая конфигурация разведки

- runtime: `llamafile v0.10.0`
- модель: `GigaChat3-10B-A1.8B-q6_k.gguf`
- профиль: `Q6_K`
- стартовый контекст: `4096`
- режим запуска: `--no-jinja --chat-template gigachat`
- порт разведки: `8091`

## Что умеет проект уже сейчас

- поднимать локальную модель через `llamafile` как backend
- отдавать очищенный OpenAI-compatible chat API через local proxy
- использовать собственный browser UI без утечки служебных токенов
- выполнять shell smoke test
- принимать запросы из Python-клиента
- прогонять локальные benchmark-замеры качества и скорости

## Быстрый старт

```bash
cd ~/ai/gigachat-localhost
./bootstrap.sh bootstrap
./llm.sh start
./llm.sh open
```

Проверка:

```bash
./llm.sh health
./llm.sh test "Напиши одно предложение о пользе локальных LLM."
python3 client.py "Сделай короткий ответ по-русски"
curl --compressed -I http://127.0.0.1:8091/
```

Остановка:

```bash
./llm.sh stop
```

## Структура проекта

- `bootstrap.sh` — скачивание `llamafile` и стартовой модели
- `download-model.sh` — загрузка `Q6_K` или `Q8_0`
- `start.sh` / `stop.sh` — запуск и остановка backend + proxy
- `proxy.py` — local chat proxy и web UI
- `healthcheck.sh` — проверка `/v1/models` и `/healthz`
- `prompt-test.sh` — тестовый запрос к proxy `/v1/chat/completions`
- `llm.sh` — основной helper
- `client.py` — минимальный Python-клиент
- `CONFIG.md` — пояснение параметров запуска
- `FEASIBILITY.md` — техническая оценка
- `SMOKE_TEST_RESULT.md` — зафиксированный результат smoke test
- `PROJECT_OVERVIEW.html` — обзор проекта
- `CHEATSHEET.html` — короткая HTML-шпаргалка

## Практические сценарии

- локальный чат в браузере без облака
- локальный backend для OpenAI-compatible PoC
- анализ и суммаризация текста на русском и английском
- проверка интеграций агентов на небольшой локальной модели
- privacy-friendly fallback для внутренних экспериментов

## Результаты тестирования

В проект уже включены практические замеры локального стека.

Краткий итог:

- локальный quality micro-suite: `7/8`
- средняя e2e latency через proxy: `1.63 s`
- средняя скорость генерации backend: `48.89 tok/s`
- средняя total throughput через proxy: `100.85 tok/s`

Что это значит на практике:

- для локального чата, PoC и текстовых задач качество выглядит рабочим
- на простом factual, instruction following и базовом коде модель ведет себя уверенно
- на логических задачах reasoning-уровня возможны ошибки
- по скорости локальный стек заметно медленнее опубликованных server-side benchmark-цифр, что ожидаемо для `GGUF Q6_K` и локального runtime на Mac

Полный отчет:

- `BENCHMARK_REPORT.md`
- `benchmark.py`

## Сравнение с открытыми источниками

В документации проекта используется честное инженерное сравнение с официально опубликованными данными:

- quality benchmarks из официального repo `GigaChat 3 Lightning`
- speed benchmarks из официальной model card

Но важно:

- это не apples-to-apples сравнение
- официальные цифры получены на server-side стеке `vLLM/SGLang`, `bf16`, местами `MTP`
- текущий локальный проект использует `GGUF Q6_K + llamafile backend + local proxy`

Поэтому опубликованные выводы нужно трактовать так:

- локальный проект подтверждает практическую пригодность модели
- локальный проект не претендует на воспроизведение официальных throughput-результатов один в один

## Для кого это

- для разработчиков, которым нужен локальный LLM backend без сложной инфраструктуры
- для PoC и экспериментов с OpenAI-compatible API
- для локального чата и анализа текста на macOS Apple Silicon

## Для кого это не лучший выбор

- для production-кластера
- для тяжелых многопользовательских нагрузок
- для агрессивных контекстов и memory-heavy агентных пайплайнов без отдельной настройки

## Ограничения

- target `16 GB RAM` здесь инженерный и реалистичный, но не гарантирует комфорт на больших контекстах
- основной безопасный профиль сейчас: `Q6_K + ctx 4096`
- для надежного старта нужен override chat template:
  - `--no-jinja --chat-template gigachat`
- `Q8_0` не стоит считать дефолтом под 16 ГБ без дополнительной проверки
- прямой chat mode `llamafile` для этой модели не подходит как user-facing интерфейс без дополнительного слоя обработки

## Почему нужен proxy

Для `GigaChat3-10B-A1.8B` выяснилось, что сырой `llamafile` chat-serving слой для этого GGUF:

- может отдавать служебные токены вроде `<|message_sep|>`
- может некорректно продолжать ответ на коротких репликах вроде `повтори`

При этом сама модель и backend-инференс работают нормально.

Рабочий путь в этом проекте:

- `llamafile` используется как backend через `/v1/completions`
- `proxy.py` вручную рендерит prompt в GigaChat-формате
- proxy задает корректные `stop` markers
- UI и `chat.completions` получают уже очищенный ответ

## Как проверять UI из CLI

Пользовательский UI проекта можно проверять так:

```bash
curl -I http://127.0.0.1:8091/
```

Для обычного использования UI открывается в браузере через:

```bash
./llm.sh open
```

## Почему это важно

Это уже не просто гипотеза совместимости. На текущем этапе подтверждено, что под новый проект существует жизнеспособный локальный путь без Docker, без k8s и без тяжелой инфраструктуры.

## Что дальше

Следующий этап:

- проверить несколько профилей памяти для target `16 GB`
- решить, достаточно ли встроенного web UI `llamafile`
- затем вынести проект в отдельный GitHub-репозиторий

## Документы

- `FEASIBILITY.md` — техническая оценка и риски
- `RECON_STATUS.md` — краткий статус разведки
- `CONFIG.md` — параметры запуска и память
- `GITHUB_METADATA.md` — готовые поля для GitHub About/Topics
- `BENCHMARK_REPORT.md` — локальные замеры качества и скорости
