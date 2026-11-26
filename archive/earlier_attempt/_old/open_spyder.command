#!/bin/zsh
set -euo pipefail

PROJECT_DIR="${0:A:h}"
PYTHON_BIN="$PROJECT_DIR/.venv/bin/python"
SPYDER_APP="/Applications/Spyder.app"
CONFIG_DIR="$PROJECT_DIR/.local/spyder-config"
CONFIG_FILE="$CONFIG_DIR/spyder.ini"

if [[ ! -x "$PYTHON_BIN" ]]; then
  print -u2 "Missing $PYTHON_BIN. Create the environment and install requirements first."
  exit 1
fi
if [[ ! -d "$SPYDER_APP" ]]; then
  print -u2 "Spyder was not found at $SPYDER_APP."
  exit 1
fi

"$PYTHON_BIN" -c 'import spyder_kernels; assert spyder_kernels.__version__ == "2.1.1"' || {
  print -u2 "Install the compatible kernel with: .venv/bin/python -m pip install -r requirements.txt"
  exit 1
}

mkdir -p "$CONFIG_DIR"
"$PYTHON_BIN" - "$CONFIG_FILE" "$PYTHON_BIN" <<'PY'
import configparser
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
interpreter = sys.argv[2]
config = configparser.ConfigParser()
if path.exists():
    config.read(path)
if not config.has_section("main"):
    config.add_section("main")
config.set("main", "version", "70.1.0")
if not config.has_section("main_interpreter"):
    config.add_section("main_interpreter")
config.set("main_interpreter", "default", "False")
config.set("main_interpreter", "custom", "True")
config.set("main_interpreter", "custom_interpreter", interpreter)
config.set("main_interpreter", "custom_interpreters_list", repr([interpreter]))
with path.open("w") as handle:
    config.write(handle)
PY

SPYDER_EXECUTABLE="$SPYDER_APP/Contents/MacOS/Spyder"
"$SPYDER_EXECUTABLE" --new-instance --conf-dir "$CONFIG_DIR" --workdir "$PROJECT_DIR" \
  >"$CONFIG_DIR/launcher.log" 2>&1 &!
