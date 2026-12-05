#!/bin/bash
# Loads MAILJET_API_KEY from ${ENV_FILE:-.env} and runs pull_via_messages.py, logging to data/pull_messages.log
cd "$(dirname "$0")"
set -a; . "${ENV_FILE:-.env}"; set +a
exec python3 -u pull_via_messages.py "$@" > data/pull_messages.log 2>&1
