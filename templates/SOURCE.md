# Chat template provenance

- File: `chat_template.jinja` (54479 bytes)
- Source: https://huggingface.co/Moore2877/Qwen-Fixed-Chat-Templates-llamacpp
- Commit: `087f107e771452e7b5d91f1aef5a57be33a6fa0a` (ref `main`, fetched 2026-12-07)
- Version: `qwen3.8-llamacpp-agentic-v20.1`
- SHA256: `7e635582ba12358db346c2bce680344d4c26447dd982bbc62b7eb6b506df2265`
- License: Apache-2.0 (base: froggeric/Qwen-Fixed-Chat-Templates v21.3; agentic layer: Moore2877)

Файл вендорится в репозитории и вшивается в образ при сборке (`COPY templates/ /app/templates/`).
Запуск контейнера не обращается к huggingface.co за шаблоном.

Обновление: `python scripts/update-template.py` + пересборка `llama-server`.
