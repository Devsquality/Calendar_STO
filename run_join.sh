#!/bin/bash
# Loads MAILJET_API_KEY from ${ENV_FILE:-.env} and runs join_country.py, logging to data/join.log
cd "$(dirname "$0")"
set -a; . "${ENV_FILE:-.env}"; set +a
exec python3 -u join_country.py "$@" > data/join.log 2>&1
