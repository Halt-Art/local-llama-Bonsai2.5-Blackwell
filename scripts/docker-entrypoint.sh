#!/bin/sh
# Entrypoint образа llama-server.
# Пробрасывает аргументы в llama-server и добавляет --mmproj, если включён vision
# (LOAD_VISION=1) и файл проекции уже скачан в volume (это делает init-models).
set -eu

MMPROJ="${MMPROJ_PATH:-/models/bonsai25-27b-mmproj-q8_0.gguf}"

if [ "${LOAD_VISION:-0}" = "1" ]; then
  if [ -f "$MMPROJ" ]; then
    set -- "$@" --mmproj "$MMPROJ"
  else
    echo "!!! LOAD_VISION=1, но mmproj не найден: $MMPROJ (сначала выполните init-models)" >&2
    exit 1
  fi
fi

exec /app/build/bin/llama-server "$@"
