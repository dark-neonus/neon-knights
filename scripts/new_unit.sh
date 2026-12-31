#!/usr/bin/env bash
# scripts/new_unit.sh RACE ID "Name" --from EXISTING_ID
exec python3 "$(dirname "$0")/new_content.py" unit "$@"
