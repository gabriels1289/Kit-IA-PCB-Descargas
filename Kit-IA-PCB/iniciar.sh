#!/bin/sh
set -eu
KIT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
command -v uv >/dev/null 2>&1 || { echo "Instala uv desde https://docs.astral.sh/uv/getting-started/installation/" >&2; exit 2; }
exec uv run --no-project --python 3.11 python "$KIT_DIR/scripts/bootstrap.py" init --root "$PWD" --install "$@"
