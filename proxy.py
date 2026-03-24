#!/usr/bin/env python3

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


DEVELOPER_SYSTEM = """You are a helpful assistant.
- Follow system and user instructions.
- Reply in the user's language when possible.
- Be concise unless the user asks for detail.
- Do not output internal role separators or service tokens."""


def load_config(path: str) -> dict:
    config = {}
    if not os.path.exists(path):
        return config
    with open(path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip().strip('"')
    return config


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG = load_config(os.path.join(ROOT_DIR, "config.env")) or load_config(
    os.path.join(ROOT_DIR, "config.env.example")
)
HOST = CONFIG.get("HOST", "127.0.0.1")
PORT = int(CONFIG.get("PORT", "8091"))
BACKEND_PORT = int(CONFIG.get("BACKEND_PORT", "8092"))
MODEL_ALIAS = CONFIG.get("MODEL_ALIAS", "gigachat3-lightning-q6k")
BACKEND_BASE = f"http://127.0.0.1:{BACKEND_PORT}"


def render_prompt(messages: list[dict]) -> str:
    parts = [
        "<s>developer system<|role_sep|>\n",
        DEVELOPER_SYSTEM,
        "\n<|message_sep|>\n\n",
    ]

    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")

        if role == "tool":
            role = "function result"

        if role not in {"system", "user", "assistant", "function result"}:
            role = "user"

        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False)

        parts.extend(
            [
                f"{role}<|role_sep|>\n",
                content,
                "\n<|message_sep|>\n\n",
            ]
        )

    if not messages or messages[-1].get("role") != "assistant":
        parts.append("assistant<|role_sep|>\n")

    return "".join(parts)


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"^\s*(\[\]|<\|[^>]+?\|>|\n)+", "", text)
    text = re.sub(r"(<\|message_sep\|>.*)$", "", text, flags=re.DOTALL)
    text = re.sub(r"(<\|role_sep\|>.*)$", "", text, flags=re.DOTALL)
    return text.strip()


def backend_completion(prompt: str, temperature: float, max_tokens: int) -> tuple[str, str, dict]:
    payload = {
        "model": MODEL_ALIAS,
        "prompt": prompt,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stop": ["<|message_sep|>", "</s>"],
    }
    request = urllib.request.Request(
        f"{BACKEND_BASE}/v1/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        body = json.loads(response.read().decode("utf-8"))
    choice = body.get("choices", [{}])[0]
    text = clean_text(choice.get("text", ""))
    finish_reason = choice.get("finish_reason", "stop")
    usage = body.get("usage", {})
    return text, finish_reason, usage


UI_HTML = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>GigaChat Localhost</title>
  <style>
    :root {
      --bg: #0b0b0c;
      --panel: #111214;
      --panel-2: #17181b;
      --ink: #f2f2f3;
      --muted: #9b9ea6;
      --line: #26282d;
      --accent: #ffffff;
      --user-bg: #1d1f24;
      --assistant-bg: #141519;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--ink);
      background: var(--bg);
      min-height: 100vh;
    }
    .wrap {
      max-width: 980px;
      margin: 0 auto;
      padding: 20px 16px 28px;
    }
    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
    }
    .topbar {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 14px;
      padding: 0 2px;
    }
    .topbar-left {
      display: grid;
      gap: 6px;
    }
    .title {
      margin: 0;
      font-size: 18px;
      font-weight: 700;
    }
    .subtitle {
      margin: 0;
      font-size: 13px;
      color: var(--muted);
      line-height: 1.5;
    }
    .subtitle a {
      color: var(--ink);
      text-decoration: none;
      border-bottom: 1px solid #3a3d45;
    }
    .subtitle a:hover {
      border-bottom-color: #6a6e77;
    }
    .status {
      font-size: 13px;
      color: var(--muted);
      max-width: 280px;
      line-height: 1.5;
      text-align: right;
    }
    .chat {
      min-height: 62vh;
      max-height: 62vh;
      overflow-y: auto;
      padding: 12px;
      display: grid;
      gap: 12px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
    }
    .msg {
      padding: 14px 16px;
      border-radius: 14px;
      white-space: pre-wrap;
      line-height: 1.6;
      border: 1px solid var(--line);
    }
    .user {
      background: var(--user-bg);
      margin-left: 12%;
    }
    .assistant {
      background: var(--assistant-bg);
      margin-right: 12%;
    }
    .role {
      display: block;
      margin-bottom: 6px;
      font-size: 12px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: .08em;
      color: var(--muted);
    }
    .composer {
      margin-top: 14px;
      padding: 14px;
    }
    textarea {
      width: 100%;
      min-height: 110px;
      resize: vertical;
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 14px 16px;
      font: inherit;
      background: var(--panel-2);
      color: var(--ink);
      outline: none;
    }
    textarea:focus {
      border-color: #3a3d45;
    }
    .row {
      display: flex;
      gap: 12px;
      justify-content: space-between;
      align-items: center;
      margin-top: 12px;
      flex-wrap: wrap;
    }
    .actions {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    button {
      border: 0;
      border-radius: 999px;
      padding: 12px 16px;
      font: 600 14px/1 ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      cursor: pointer;
      transition: transform .15s ease, opacity .15s ease, box-shadow .15s ease;
    }
    button:hover {
      transform: translateY(-1px);
    }
    button:disabled {
      opacity: .6;
      cursor: wait;
      transform: none;
    }
    .send {
      background: #f2f2f3;
      color: #0b0b0c;
    }
    .clear {
      background: #1e2025;
      color: var(--ink);
    }
    .meta { color: var(--muted); font-size: 14px; }
    .empty {
      display: grid;
      place-items: center;
      min-height: 420px;
      padding: 32px 18px;
      text-align: center;
      color: var(--muted);
    }
    .empty strong {
      display: block;
      color: var(--ink);
      font-size: 20px;
      margin-bottom: 8px;
    }
    @media (max-width: 760px) {
      .chat {
        max-height: none;
        min-height: 54vh;
      }
      .user,
      .assistant {
        margin-left: 0;
        margin-right: 0;
      }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <div class="topbar-left">
        <h1 class="title">GigaChat Localhost</h1>
        <p class="subtitle">Модель: GigaChat 3.1 Lightning · <a href="https://gitverse.ru/GigaTeam/gigachat3.1" target="_blank" rel="noreferrer">исходный репозиторий</a></p>
      </div>
      <div class="status">Локальный чат<br>Вся обработка идет на этой машине и не отправляется во внешнюю сеть.</div>
    </div>

    <section id="chat" class="chat"></section>

    <section class="composer panel">
      <textarea id="prompt" placeholder="Введите сообщение..."></textarea>
      <div class="row">
        <div class="meta">Cmd/Ctrl + Enter для отправки</div>
        <div class="actions">
          <button id="clear" class="clear" type="button">Очистить</button>
          <button id="send" class="send" type="button">Отправить</button>
        </div>
      </div>
    </section>
  </div>
  <script>
    const chat = document.getElementById('chat');
    const promptEl = document.getElementById('prompt');
    const sendBtn = document.getElementById('send');
    const clearBtn = document.getElementById('clear');
    let messages = [];

    function render() {
      chat.innerHTML = '';
      if (!messages.length) {
        const empty = document.createElement('div');
        empty.className = 'empty';
        empty.innerHTML = '<div><strong>Готов к диалогу</strong>Отправьте первый prompt и начнем локальную сессию.</div>';
        chat.appendChild(empty);
        return;
      }
      for (const item of messages) {
        const box = document.createElement('div');
        box.className = `msg ${item.role}`;
        box.innerHTML = `<span class="role">${item.role}</span>${item.content.replace(/</g, '&lt;')}`;
        chat.appendChild(box);
      }
      window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
    }

    async function send() {
      const text = promptEl.value.trim();
      if (!text) return;
      promptEl.value = '';
      messages.push({ role: 'user', content: text });
      render();
      sendBtn.disabled = true;
      try {
        const response = await fetch('/v1/chat/completions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            model: '__MODEL_ALIAS__',
            messages,
            temperature: 0.2,
            max_tokens: 240
          })
        });
        const data = await response.json();
        const content = data.choices?.[0]?.message?.content || '(пустой ответ)';
        messages.push({ role: 'assistant', content });
        render();
      } catch (error) {
        messages.push({ role: 'assistant', content: 'Ошибка запроса: ' + error.message });
        render();
      } finally {
        sendBtn.disabled = false;
      }
    }

    sendBtn.addEventListener('click', send);
    clearBtn.addEventListener('click', () => {
      messages = [];
      render();
    });
    promptEl.addEventListener('keydown', (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
        send();
      }
    });
    render();
  </script>
</body>
</html>
""".replace("__MODEL_ALIAS__", MODEL_ALIAS)


class Handler(BaseHTTPRequestHandler):
    def _head_only(self, content_type: str = "text/plain; charset=utf-8", content_length: int = 0, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(content_length))
        self.end_headers()

    def _send_json(self, payload: dict, status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_html(self, html: str, status: int = 200) -> None:
        data = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            self._send_html(UI_HTML)
            return
        if self.path == "/healthz":
            self._send_json({"status": "ok", "backend": BACKEND_BASE, "model": MODEL_ALIAS})
            return
        if self.path == "/v1/models":
            now = int(time.time())
            self._send_json(
                {
                    "object": "list",
                    "data": [
                        {
                            "id": MODEL_ALIAS,
                            "object": "model",
                            "created": now,
                            "owned_by": "gigachat-localhost-proxy",
                        }
                    ],
                }
            )
            return
        self._send_json({"error": "Not found"}, status=404)

    def do_HEAD(self) -> None:
        if self.path in {"/", "/index.html"}:
            self._head_only("text/html; charset=utf-8", len(UI_HTML.encode("utf-8")))
            return
        if self.path == "/healthz":
            payload = json.dumps({"status": "ok", "backend": BACKEND_BASE, "model": MODEL_ALIAS}, ensure_ascii=False).encode("utf-8")
            self._head_only("application/json; charset=utf-8", len(payload))
            return
        if self.path == "/v1/models":
            payload = json.dumps(
                {
                    "object": "list",
                    "data": [{"id": MODEL_ALIAS, "object": "model", "created": int(time.time()), "owned_by": "gigachat-localhost-proxy"}],
                },
                ensure_ascii=False,
            ).encode("utf-8")
            self._head_only("application/json; charset=utf-8", len(payload))
            return
        self._head_only("application/json; charset=utf-8", 0, status=404)

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self._send_json({"error": "Not found"}, status=404)
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length)
        try:
            body = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON"}, status=400)
            return

        messages = body.get("messages", [])
        if not isinstance(messages, list):
            self._send_json({"error": "messages must be a list"}, status=400)
            return

        temperature = float(body.get("temperature", 0.2))
        max_tokens = int(body.get("max_tokens", 256))

        try:
            prompt = render_prompt(messages)
            text, finish_reason, usage = backend_completion(prompt, temperature, max_tokens)
        except urllib.error.URLError as exc:
            self._send_json({"error": f"Backend unavailable: {exc}"}, status=502)
            return
        except Exception as exc:
            self._send_json({"error": f"Proxy failure: {exc}"}, status=500)
            return

        now = int(time.time())
        payload = {
            "id": f"chatcmpl-proxy-{now}",
            "object": "chat.completion",
            "created": now,
            "model": MODEL_ALIAS,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop" if finish_reason == "stop" else finish_reason,
                    "message": {
                        "role": "assistant",
                        "content": text,
                    },
                }
            ],
            "usage": usage,
        }
        self._send_json(payload)

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), fmt % args))


def main() -> int:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"proxy listening on http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
