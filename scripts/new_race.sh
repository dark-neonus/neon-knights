#!/usr/bin/env bash
# scripts/new_race.sh NAME --from RACE [--letter L]
exec python3 "$(dirname "$0")/new_content.py" race "$@"
