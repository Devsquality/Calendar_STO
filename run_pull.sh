#!/bin/bash
# Loads MAILJET_API_KEY from ${ENV_FILE:-.env} and runs pull_clicks.py, logging to data/pull_clicks.log
cd "$(dirname "$0")"
set -a; . "${ENV_FILE:-.env}"; set +a
exec python3 -u pull_clicks.py "$@" > data/pull_clicks.log 2>&1
