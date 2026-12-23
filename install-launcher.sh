#!/bin/bash
set -euo pipefail
project_dir="$(cd "$(dirname "$0")" && pwd)"
support_dir="$HOME/Library/Application Support/Local Studio"
python_path="$HOME/ComfyUI-Installs/ComfyUI/standalone-env/bin/python"
if [[ ! -x "$python_path" ]]; then
  printf '%s\n' 'ComfyUI Python was not found at the expected path. See README.md.' >&2
  exit 1
fi
mkdir -p "$support_dir" "$HOME/Applications"
cp "$project_dir/server.py" "$project_dir/index.html" "$support_dir/"
osacompile -o "$HOME/Applications/Local Studio.app" "$project_dir/launcher.applescript"
printf '%s\n' 'Installed Local Studio in your Applications folder.'
