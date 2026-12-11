#!/bin/sh
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$APP_DIR"

# Sessões Wayland: usar o plugin nativo do Qt por padrão (README.md).
if [ -n "${WAYLAND_DISPLAY:-}" ] && [ -z "${QT_QPA_PLATFORM:-}" ]; then
    QT_QPA_PLATFORM=wayland
    export QT_QPA_PLATFORM
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "MIO Kitchen requer Python 3.9 ou mais recente." >&2
    echo "Instale com: sudo apt install python3 python3-venv python3-dev liblzo2-dev build-essential libxcb-cursor0 libegl1 libgl1" >&2
    exit 127
fi

PYTHON="$APP_DIR/.venv/bin/python"

# Primeira execução (ou .venv removido): criar o ambiente e instalar as
# dependências. Sem isso o programa quebrava com "No module named 'PySide6'"
# ao cair para o Python do sistema, que não tem as dependências do projeto.
if [ ! -x "$PYTHON" ]; then
    echo "MIO Kitchen: ambiente (.venv) não encontrado. Criando e instalando dependências..."
    echo "Isso só acontece na primeira vez e pode demorar alguns minutos."
    if ! python3 -m venv "$APP_DIR/.venv"; then
        echo "Falha ao criar .venv. Instale os pacotes do sistema e tente de novo:" >&2
        echo "  sudo apt install python3-venv python3-dev liblzo2-dev build-essential libxcb-cursor0 libegl1 libgl1" >&2
        exit 1
    fi
    "$PYTHON" -m pip install -U pip
    "$PYTHON" -m pip install -r "$APP_DIR/requirements.txt"
fi

# .venv existe mas está incompleto (dependências removidas/nunca instaladas).
if ! "$PYTHON" -c "import PySide6, qfluentwidgets" >/dev/null 2>&1; then
    echo "MIO Kitchen: instalando dependências que faltam no .venv..."
    "$PYTHON" -m pip install -r "$APP_DIR/requirements.txt"
fi

exec "$PYTHON" "$APP_DIR/tool.py" "$@"
