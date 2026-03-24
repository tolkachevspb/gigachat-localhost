# CONFIG

## Основной профиль

Текущий рекомендуемый baseline для локального запуска:

- модель: `GigaChat3-10B-A1.8B-q6_k.gguf`
- контекст: `4096`
- parallel: `1`
- GPU offload: `all`
- backend port: `8092`
- proxy/UI port: `8091`
- cache:
  - `K = q8_0`
  - `V = q8_0`
- chat template:
  - `--no-jinja --chat-template gigachat`

## Почему именно так

Это самый практичный баланс между:

- шансом запуска на target-профиле `16 GB RAM`
- приемлемой скоростью
- простотой bootstrap
- воспроизводимостью

## Ключевые параметры

- `MODEL_FILE` — путь к GGUF
- `CTX_SIZE` — длина контекста
- `THREADS` — CPU threads для генерации
- `THREADS_BATCH` — threads для batch-этапов
- `BATCH_SIZE` — размер batch
- `UBATCH_SIZE` — внутренний micro-batch
- `GPU_LAYERS` — сколько слоев отдать на GPU
- `PARALLEL` — число параллельных слотов
- `FLASH_ATTN` — включение flash attention
- `CONT_BATCHING` — continuous batching
- `CACHE_TYPE_K` / `CACHE_TYPE_V` — тип KV cache
- `JINJA` / `CHAT_TEMPLATE` — способ рендеринга chat template
- `BACKEND_PORT` — внутренний порт backend `llamafile`

## Когда уменьшать нагрузку

Уменьшайте настройки, если:

- система уходит в swap
- интерфейс начинает тормозить
- старт модели занимает слишком много памяти
- при генерации видны признаки memory pressure

## Что уменьшать в первую очередь

1. `CTX_SIZE`: сначала `4096 -> 3072 -> 2048`
2. `BATCH_SIZE` и `UBATCH_SIZE`: сначала `512 -> 256`
3. `THREADS` и `THREADS_BATCH`: снизить до `4`

## Когда пробовать Q8_0

`Q8_0` можно пробовать, если:

- у машины фактически больше запаса RAM
- нужен чуть более качественный квант
- устраивает больший memory footprint

Но для target-профиля `16 GB` это не лучший стартовый выбор.

## Почему пользовательский слой идет через proxy

На практике выяснилось, что сырой `chat.completions` режим `llamafile` для этого GGUF не дает хорошего UX:

- в ответ могут протекать служебные токены
- короткие реплики могут уходить в неудачное продолжение

Поэтому пользовательский слой в проекте устроен так:

- `llamafile` работает как backend-инференс
- `proxy.py` ходит в `/v1/completions`
- proxy вручную формирует prompt
- proxy задает `stop = ["<|message_sep|>", "</s>"]`
- proxy очищает ответ и отдает уже нормальный `chat.completions`

## Что показывают локальные benchmark-замеры

На текущем baseline-профиле проект уже был проверен на практической выборке качества и скорости.

Кратко:

- локальный quality micro-suite: `7/8`
- средняя backend generation speed: `48.89 tok/s`
- средняя e2e latency через proxy: `1.63 s`

Практический смысл:

- стек хорошо подходит для локального чата, PoC и текстового анализа
- reasoning-heavy сценарии и более сложная логика требуют осторожной оценки
- сравнивать эти цифры напрямую с server-side `vLLM/SGLang` benchmark-результатами нельзя без оговорок

## Почему отключен jinja

Первая практическая попытка показала, что встроенный `tokenizer.chat_template` из GGUF не стартует стабильно в этом runtime-режиме.

Рабочий и воспроизводимый вариант:

- `JINJA="0"`
- `CHAT_TEMPLATE="gigachat"`

То есть мы не парсим template из метаданных модели, а используем встроенный шаблон `gigachat` в runtime.
