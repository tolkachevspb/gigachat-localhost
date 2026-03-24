# RECON STATUS

## Статус

Путь подтвержден, идет оформление проекта

## Текущий выбранный путь

- Runtime candidate: `llamafile v0.10.0`
- Model candidate: `ai-sage/GigaChat3-10B-A1.8B-GGUF`
- Primary quant candidate: `Q6_K`

## Почему именно этот путь

- есть официальный GGUF
- есть официальный quickstart через `llama.cpp`
- можно попробовать свежий prebuilt runtime до перехода к сборке `llama.cpp`
- `Q6_K` выглядит наиболее реалистичным под target `16 GB RAM`

## Уже подтверждено

- официальный upstream найден
- официальный GGUF найден
- официальный quickstart найден
- текущая локальная машина умеет скачать и запускать свежий `llamafile`
- `llamafile v0.10.0` реально загружает `GigaChat3-10B-A1.8B-q6_k.gguf`
- OpenAI-compatible API отвечает на `/v1/models`
- `chat.completions` работает
- для стабильного запуска нужен template override:
  - `--no-jinja --chat-template gigachat`
- проектовый flow `start -> healthcheck -> prompt-test -> stop` проходит успешно
- user-facing chat layer переведен на local proxy поверх `/v1/completions`
- проблемные ответы с утечкой служебных токенов через proxy больше не воспроизводятся

## Следующий критический шаг

Оформить проект из режима разведки в рабочий каркас:

- дополнить проект Python-клиентом и helper-командами
- проверить несколько memory-профилей вокруг target `16 GB`
- оценить, достаточно ли встроенного UI `llamafile`
- затем готовить отдельный GitHub-репозиторий
