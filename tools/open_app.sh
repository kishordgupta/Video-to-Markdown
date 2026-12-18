#!/bin/sh
# Run app.py on the GPU server and reach it from this computer at http://localhost:PORT.
# The app and the SSH tunnel live as long as this command: Ctrl-C stops both.
#     tools/open_app.sh [PORT]
# The server is V2MD_HOST=user@host, else the first line of .v2md-host at the top of the
# repository (git-ignored, so the address stays out of the repository).
HOST="${V2MD_HOST:-$(head -n 1 "$(dirname "$0")/../.v2md-host" 2>/dev/null | tr -d '[:space:]')}"
if [ -z "$HOST" ]; then
  echo "No server set: put user@host in $(cd "$(dirname "$0")/.." && pwd)/.v2md-host, or set V2MD_HOST." >&2
  exit 2
fi
PORT="${1:-8765}"
exec ssh -tt -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L "127.0.0.1:$PORT:127.0.0.1:$PORT" "$HOST" \
  "cd ~/agent-video-converter && PATH=\$HOME/.local/bin:\$PATH exec .venv/bin/python app.py --port $PORT"
