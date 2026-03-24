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
      --bg: #f2efe8;
      --panel: #fffaf2;
      --ink: #1c1813;
      --muted: #6d655b;
      --line: #d9cfc3;
      --accent: #1f6a59;
      --accent-2: #c25f2c;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Avenir Next", "Helvetica Neue", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(31,106,89,0.13), transparent 24%),
        radial-gradient(circle at bottom right, rgba(194,95,44,0.13), transparent 22%),
        linear-gradient(180deg, #ede7dc, var(--bg));
    }
    .wrap {
      max-width: 1100px;
      margin: 0 auto;
      padding: 24px 18px 40px;
    }
    .hero, .chat, .composer {
      background: rgba(255,250,242,0.9);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 20px 60px rgba(49, 34, 18, 0.1);
      backdrop-filter: blur(10px);
    }
    .hero { padding: 24px; margin-bottom: 18px; }
    .eyebrow {
      display: inline-block;
      padding: 6px 10px;
      border-radius: 999px;
      background: rgba(31,106,89,0.1);
      color: var(--accent);
      font-size: 12px;
      font-weight: 800;
      letter-spacing: .08em;
      text-transform: uppercase;
    }
    h1 {
      margin: 14px 0 8px;
      font-size: clamp(28px, 5vw, 52px);
      line-height: .95;
    }
    .sub {
      margin: 0;
      color: var(--muted);
      font-size: 16px;
      line-height: 1.5;
    }
    .chat {
      min-height: 420px;
      padding: 18px;
      display: grid;
      gap: 12px;
      margin-bottom: 16px;
    }
    .msg {
      padding: 14px 16px;
      border-radius: 18px;
      white-space: pre-wrap;
      line-height: 1.6;
    }
    .user {
      background: rgba(194,95,44,0.1);
      margin-left: 10%;
    }
    .assistant {
      background: rgba(31,106,89,0.1);
      margin-right: 10%;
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
      padding: 16px;
    }
    textarea {
      width: 100%;
      min-height: 120px;
      resize: vertical;
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 14px;
      font: inherit;
      background: #fffdf8;
      color: var(--ink);
    }
    .row {
      display: flex;
      gap: 12px;
      justify-content: space-between;
      align-items: center;
      margin-top: 12px;
      flex-wrap: wrap;
    }
    button {
      border: 0;
      border-radius: 999px;
      padding: 12px 18px;
      font: 700 14px/1 "Avenir Next", sans-serif;
      cursor: pointer;
    }
    .send { background: var(--accent); color: white; }
    .clear { background: rgba(28,24,19,0.08); color: var(--ink); }
    .meta { color: var(--muted); font-size: 14px; }
  </style>
</head>
<body>
  <div class="wrap">
    <section class="hero">
      <div class="eyebrow">GigaChat Localhost</div>
      <h1>Локальный чат</h1>
      <p class="sub">Тонкий local UI поверх собственного chat-proxy для GigaChat. Здесь ответы очищаются от служебных разделителей модели, которые утекали через стандартный chat-serving слой.</p>
    </section>
    <section id="chat" class="chat"></section>
    <section class="composer">
      <textarea id="prompt" placeholder="Введите сообщение..."></textarea>
      <div class="row">
        <div class="meta">Endpoint: /v1/chat/completions</div>
        <div>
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
        const msg = document.createElement('div');
        msg.className = 'msg assistant';
        msg.innerHTML = '<span class="role">assistant</span>Готов к диалогу.';
        chat.appendChild(msg);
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
