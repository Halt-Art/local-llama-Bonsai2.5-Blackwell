#!/usr/bin/env python3
"""Обновляет вендоренный шаблон чата из Hugging Face (нужен интернет; запускается ВРУЧНУЮ).

Шаблон вшивается в образ при сборке, поэтому после обновления пересоберите образ:
    python scripts/update-template.py
    docker compose -f docker-compose-pq2.yml --env-file .env build llama-server
(CUDA-слои закэшированы — пересборка занимает секунды, если менялся только шаблон.)

Использование:
    python scripts/update-template.py                 # последний main
    python scripts/update-template.py --ref <commit>  # конкретный коммит/ветка/тег
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import urllib.request

DEFAULT_REPO = "Moore2877/Qwen-Fixed-Chat-Templates-llamacpp"
FILENAME = "chat_template.jinja"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL_DIR = os.path.join(ROOT, "templates")


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--ref", default="main", help="ветка, тег или commit sha (по умолчанию main)")
    args = ap.parse_args()

    # Резолвим ref в неизменяемый commit sha
    meta = json.loads(fetch(f"https://huggingface.co/api/models/{args.repo}/revision/{args.ref}"))
    commit = meta["sha"]
    print(f"=== {args.repo} @ {args.ref} -> commit {commit}")

    raw = fetch(f"https://huggingface.co/{args.repo}/resolve/{commit}/{FILENAME}")
    if not raw.lstrip().startswith(b"{%"):
        print("!!! FATAL: ответ не похож на Jinja-шаблон (не начинается с {%). Файл не сохранён.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(TPL_DIR, exist_ok=True)
    dest = os.path.join(TPL_DIR, FILENAME)
    with open(dest, "wb") as f:
        f.write(raw)

    sha256 = hashlib.sha256(raw).hexdigest()
    m = re.search(rb'template_version\s*=\s*"([^"]+)"', raw[:4000])
    version = m.group(1).decode() if m else "unknown"
    today = datetime.date.today().isoformat()

    source_md = f"""# Chat template provenance

- File: `chat_template.jinja` ({len(raw)} bytes)
- Source: https://huggingface.co/{args.repo}
- Commit: `{commit}` (ref `{args.ref}`, fetched {today})
- Version: `{version}`
- SHA256: `{sha256}`
- License: Apache-2.0 (base: froggeric/Qwen-Fixed-Chat-Templates v21.3; agentic layer: Moore2877)

Файл вендорится в репозитории и вшивается в образ при сборке (`COPY templates/ /app/templates/`).
Запуск контейнера не обращается к huggingface.co за шаблоном.

Обновление: `python scripts/update-template.py` + пересборка `llama-server`.
"""
    with open(os.path.join(TPL_DIR, "SOURCE.md"), "w", encoding="utf-8") as f:
        f.write(source_md)

    print(f"=== Сохранено: {dest}")
    print(f"=== Версия: {version} | sha256: {sha256}")
    print("=== Не забудьте пересобрать образ: docker compose -f docker-compose-pq2.yml --env-file .env build llama-server")


if __name__ == "__main__":
    main()
