#!/bin/sh
# Run app.py on the GPU server and reach it from this computer at http://localhost:PORT.
# The app and the SSH tunnel live as long as this command: Ctrl-C stops both.
#     tools/open_app.sh [PORT]        V2MD_HOST=user@host to use another machine
HOST="${V2MD_HOST:-user@gpu-server}"
PORT="${1:-8765}"
exec ssh -tt -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L "127.0.0.1:$PORT:127.0.0.1:$PORT" "$HOST" \
  "cd ~/agent-video-converter && PATH=\$HOME/.local/bin:\$PATH exec .venv/bin/python app.py --port $PORT"
